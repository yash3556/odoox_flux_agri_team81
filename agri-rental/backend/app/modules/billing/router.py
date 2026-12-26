from datetime import datetime, timezone
from typing import Annotated, Literal

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import log_audit
from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.billing.payments_service import (
    _next_receipt_number,
    get_receivables,
    list_payments,
    record_payment,
    render_invoice_html,
    render_payment_receipt_html,
    send_payment_reminder,
)
from app.modules.billing.schemas import (
    BillAdjustment,
    BillResponse,
    PaymentCreate,
    PaymentResponse,
)
from app.modules.billing.service import adjust_bill, get_bill, list_bills

router = APIRouter(prefix="/billing", tags=["billing"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]
FarmerUser = Annotated[CurrentUser, Depends(require_roles("farmer"))]


class FarmerPaymentClaim(BaseModel):
    amount_paise: int = Field(gt=0, le=100_000_000)
    method: Literal["upi", "bank_transfer"] = "upi"
    reference_number: str = Field(min_length=4, max_length=120)
    notes: str | None = Field(default=None, max_length=300)


@router.get("/bills", response_model=list[BillResponse])
async def get_bills(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    farmer_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
) -> list[BillResponse]:
    return await list_bills(database, farmer_id, status)


@router.get("/receivables")
async def read_receivables(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
) -> dict:
    return await get_receivables(database)


@router.get("/payments", response_model=list[PaymentResponse])
async def read_payments(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    bill_id: str | None = Query(default=None),
    farmer_id: str | None = Query(default=None),
    village: str | None = Query(default=None),
    method: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
) -> list[PaymentResponse]:
    return await list_payments(database, bill_id, farmer_id, village, method, start_date, end_date)


@router.get("/payments/{payment_id}/receipt", response_class=HTMLResponse)
async def payment_receipt_html(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    payment_id: str = Path(min_length=1, max_length=50),
) -> HTMLResponse:
    return HTMLResponse(await render_payment_receipt_html(database, payment_id))


@router.get("/bills/{bill_id}", response_model=BillResponse)
async def read_bill(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> BillResponse:
    return await get_bill(database, bill_id)


@router.patch("/bills/{bill_id}", response_model=BillResponse)
async def edit_bill(
    payload: BillAdjustment,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> BillResponse:
    return await adjust_bill(database, bill_id, payload, user)


@router.post("/bills/{bill_id}/issue", response_model=BillResponse)
async def issue_bill_route(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> BillResponse:
    from datetime import datetime, timezone
    from bson import ObjectId
    from fastapi import HTTPException
    bill = await get_bill(database, bill_id)
    if bill["status"] != "draft":
        return bill
    now = datetime.now(timezone.utc)
    await database.bills.update_one(
        {"_id": ObjectId(bill_id)},
        {"$set": {"status": "due", "issued_at": now, "updated_at": now}},
    )
    return await get_bill(database, bill_id)


@router.post("/bills/{bill_id}/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def add_payment(
    payload: PaymentCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> PaymentResponse:
    return await record_payment(database, bill_id, payload, user)


@router.post("/bills/{bill_id}/reminder")
async def queue_reminder(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> dict:
    return await send_payment_reminder(database, bill_id, user)


@router.get("/bills/{bill_id}/receipt", response_class=HTMLResponse)
async def invoice_receipt_html(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> HTMLResponse:
    return HTMLResponse(await render_invoice_html(database, bill_id))


@router.get("/me/bills/{bill_id}/receipt", response_class=HTMLResponse)
async def farmer_invoice_receipt_html(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> HTMLResponse:
    bill = await get_bill(database, bill_id)
    if bill["farmer_id"] != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "BILL_ACCESS_DENIED", "message": "You can only view your own invoices."},
        )
    return HTMLResponse(await render_invoice_html(database, bill_id))


@router.post("/me/bills/{bill_id}/payment-claim", status_code=status.HTTP_201_CREATED)
async def farmer_submit_payment_claim(
    payload: FarmerPaymentClaim,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> dict:
    bill = await get_bill(database, bill_id)
    if bill["farmer_id"] != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "BILL_ACCESS_DENIED", "message": "You can only submit payment references for your own invoices."},
        )
    if bill["status"] == "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "INVOICE_NOT_ISSUED", "message": "This draft invoice has not been issued yet."},
        )
    if bill["status"] in {"paid", "cancelled"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "BILL_NOT_PAYABLE", "message": "This invoice is already paid or cancelled."},
        )
    remaining = int(bill.get("balance_paise") or 0)
    if payload.amount_paise > remaining:
        raise HTTPException(
            status_code=422,
            detail={"code": "OVERPAYMENT_NOT_ALLOWED", "message": f"Amount exceeds remaining balance of ₹{remaining / 100:.2f}."},
        )
    now = datetime.now(timezone.utc)
    receipt_no = await _next_receipt_number(database)
    # Strictly stored as pending verification — NEVER marks invoice paid automatically!
    doc = {
        "receipt_number": receipt_no,
        "bill_id": ObjectId(bill_id),
        "invoice_number": bill.get("invoice_number"),
        "farmer_id": ObjectId(user.id),
        "amount_paise": payload.amount_paise,
        "method": payload.method,
        "status": "pending",
        "reference_number": payload.reference_number.strip(),
        "payment_date": now.date().isoformat(),
        "notes": payload.notes or "Submitted by farmer — awaiting staff verification.",
        "recorded_by": ObjectId(user.id),
        "recorded_by_name": f"{user.name} (Farmer claim)",
        "paid_at": now,
    }
    res = await database.payments.insert_one(doc)
    await log_audit(
        database,
        "payment.claim_submitted",
        "payment",
        f"Farmer {user.name} submitted pending {payload.method} ref {doc['reference_number']} (₹{payload.amount_paise / 100:.2f}) for {bill.get('invoice_number', bill_id)}",
        str(res.inserted_id),
        user,
    )
    return {
        "id": str(res.inserted_id),
        "receipt_number": receipt_no,
        "status": "pending",
        "message": "Payment reference submitted and awaiting verification by Dharti staff.",
    }


@router.post("/payments/{payment_id}/verify")
async def verify_pending_payment(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    payment_id: str = Path(min_length=1, max_length=50),
) -> dict:
    from bson.errors import InvalidId
    try:
        pay_oid = ObjectId(payment_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_ID", "message": "Payment ID is invalid."}) from None
    payment = await database.payments.find_one({"_id": pay_oid})
    if payment is None:
        raise HTTPException(status_code=404, detail={"code": "PAYMENT_NOT_FOUND", "message": "Payment not found."})
    if payment.get("status") != "pending":
        raise HTTPException(status_code=409, detail={"code": "PAYMENT_NOT_PENDING", "message": "Only pending payment claims can be verified."})
    bill_oid = payment["bill_id"]
    bill = await database.bills.find_one({"_id": bill_oid})
    if bill is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Associated invoice not found."})
    total = int(bill.get("amount_paise", 0))
    paid = int(bill.get("paid_paise", 0))
    amount = int(payment.get("amount_paise", 0))
    remaining = total - paid
    if amount > remaining:
        raise HTTPException(status_code=422, detail={"code": "OVERPAYMENT_NOT_ALLOWED", "message": f"Amount exceeds remaining balance of ₹{remaining / 100:.2f}."})
    now = datetime.now(timezone.utc)
    new_paid = paid + amount
    new_balance = total - new_paid
    new_status = "paid" if new_balance == 0 else "partially_paid"
    bill_set = {
        "paid_paise": new_paid,
        "balance_paise": new_balance,
        "payment_status": new_status,
        "status": new_status,
        "updated_at": now,
    }
    if not bill.get("issued_at"):
        bill_set["issued_at"] = now
    await database.bills.update_one({"_id": bill_oid}, {"$set": bill_set})
    await database.payments.update_one(
        {"_id": pay_oid},
        {"$set": {"status": "completed", "verified_by": user.id, "verified_by_name": user.name, "verified_at": now}},
    )
    await log_audit(
        database,
        "payment.verified",
        "payment",
        f"Verified ₹{amount / 100:.2f} ({payment.get('receipt_number')}) for invoice {bill.get('invoice_number', str(bill_oid))} → {new_status}",
        payment_id,
        user,
    )
    return {
        "id": payment_id,
        "receipt_number": payment.get("receipt_number"),
        "status": "completed",
        "invoice_status": new_status,
        "balance_paise": new_balance,
    }


@router.post("/payments/{payment_id}/reject")
async def reject_pending_payment(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    payment_id: str = Path(min_length=1, max_length=50),
) -> dict:
    from bson.errors import InvalidId
    try:
        pay_oid = ObjectId(payment_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_ID", "message": "Payment ID is invalid."}) from None
    payment = await database.payments.find_one({"_id": pay_oid})
    if payment is None:
        raise HTTPException(status_code=404, detail={"code": "PAYMENT_NOT_FOUND", "message": "Payment not found."})
    if payment.get("status") != "pending":
        raise HTTPException(status_code=409, detail={"code": "PAYMENT_NOT_PENDING", "message": "Only pending payment claims can be rejected."})
    now = datetime.now(timezone.utc)
    await database.payments.update_one(
        {"_id": pay_oid},
        {"$set": {"status": "failed", "verified_by": user.id, "verified_by_name": user.name, "verified_at": now, "notes": "Rejected by staff — payment not received."}},
    )
    await log_audit(
        database,
        "payment.rejected",
        "payment",
        f"Rejected pending claim {payment.get('receipt_number')} (₹{payment.get('amount_paise', 0) / 100:.2f})",
        payment_id,
        user,
    )
    return {"id": payment_id, "status": "failed"}
