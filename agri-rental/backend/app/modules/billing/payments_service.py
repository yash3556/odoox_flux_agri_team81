from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import log_audit
from app.core.database import serialize_document
from app.core.permissions import CurrentUser
from app.modules.billing.receipts import build_invoice_html, build_payment_receipt_html
from app.modules.billing.schemas import PaymentCreate
from app.modules.billing.service import _bill_view
from app.modules.notifications.service import _whatsapp_link


def _oid(value: str, code: str, message: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": code, "message": message}) from None


def _pay_view(doc: dict) -> dict:
    res = serialize_document(doc)
    for key in ("bill_id", "farmer_id", "recorded_by"):
        if res.get(key) is not None:
            res[key] = str(res[key])
    res.setdefault("status", "completed")
    return res


async def _next_receipt_number(database: AsyncDatabase) -> str:
    year = datetime.now(timezone.utc).year
    if hasattr(database, "counters"):
        try:
            counter = await database.counters.find_one_and_update(
                {"_id": f"receipt-{year}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=True
            )
            if counter and counter.get("seq"):
                return f"RCP-{year}-{int(counter['seq']):05d}"
        except Exception:
            pass
    count = await database.payments.count_documents({})
    return f"RCP-{year}-{count + 1:05d}"


async def record_payment(database: AsyncDatabase, bill_id: str, payload: PaymentCreate, actor: CurrentUser) -> dict:
    # 1. Idempotency check (prevents duplicate submissions on retry/double-click)
    if payload.idempotency_key:
        dup = await database.payments.find_one({"idempotency_key": payload.idempotency_key})
        if dup is not None:
            return _pay_view(dup)

    bill_oid = _oid(bill_id, "INVALID_BILL_ID", "Bill ID is invalid.")
    bill = await database.bills.find_one({"_id": bill_oid})
    if bill is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Bill was not found."})
    if bill.get("status") == "cancelled":
        raise HTTPException(status_code=409, detail={"code": "BILL_CANCELLED", "message": "Cannot record payment on a cancelled bill."})
    if bill.get("status") == "draft":
        raise HTTPException(status_code=409, detail={"code": "INVOICE_NOT_ISSUED", "message": "Issue the draft invoice before recording a payment."})

    # 2. Online payment gateway verification guard (never mark unverified online payments successful!)
    if payload.method == "online":
        if payload.gateway_status != "verified" or not payload.gateway_payment_id:
            now = datetime.now(timezone.utc)
            receipt_no = await _next_receipt_number(database)
            failed_doc = {
                "receipt_number": receipt_no, "bill_id": bill_oid, "farmer_id": bill["farmer_id"],
                "invoice_number": bill.get("invoice_number"), "amount_paise": payload.amount_paise,
                "method": payload.method, "status": "failed" if payload.gateway_status == "failed" else "pending",
                "reference_number": payload.gateway_payment_id or payload.reference_number,
                "payment_date": payload.payment_date or now.date().isoformat(),
                "notes": payload.notes or "Online gateway payment not verified.",
                "recorded_by": ObjectId(actor.id), "recorded_by_name": actor.name, "paid_at": now,
            }
            await database.payments.insert_one(failed_doc)
            raise HTTPException(
                status_code=422,
                detail={"code": "ONLINE_PAYMENT_NOT_VERIFIED", "message": "Online payment cannot be marked successful without verified gateway confirmation."},
            )

    # 3. Duplicate reference guard for same bill
    ref = (payload.reference_number or payload.gateway_payment_id or "").strip() or None
    if ref:
        dup_ref = await database.payments.find_one({"bill_id": bill_oid, "reference_number": ref, "status": "completed"})
        if dup_ref is not None:
            raise HTTPException(
                status_code=409,
                detail={"code": "DUPLICATE_PAYMENT_REFERENCE", "message": f"Reference '{ref}' was already recorded for this invoice."},
            )

    total = int(bill.get("amount_paise", 0))
    paid = int(bill.get("paid_paise", 0))
    remaining = total - paid
    if payload.amount_paise > remaining:
        raise HTTPException(
            status_code=422,
            detail={"code": "OVERPAYMENT_NOT_ALLOWED", "message": f"Payment exceeds outstanding balance of ₹{remaining / 100:.2f}."},
        )

    now = datetime.now(timezone.utc)
    receipt_no = await _next_receipt_number(database)
    new_paid = paid + payload.amount_paise
    new_balance = total - new_paid
    payment_status = "paid" if new_balance == 0 else "partially_paid"
    updated_bill = await database.bills.find_one_and_update(
        {"_id": bill_oid, "paid_paise": paid if "paid_paise" in bill else {"$exists": False}},
        {"$set": {
            "paid_paise": new_paid, "balance_paise": new_balance,
            "payment_status": payment_status, "status": payment_status, "updated_at": now,
        }},
    )
    if updated_bill is None:
        raise HTTPException(status_code=409, detail={"code": "BILL_CONCURRENCY_CONFLICT", "message": "Invoice balance changed concurrently; retry payment."})

    doc = {
        "receipt_number": receipt_no, "bill_id": bill_oid,
        "invoice_number": bill.get("invoice_number"), "farmer_id": bill["farmer_id"],
        "amount_paise": payload.amount_paise, "method": payload.method,
        "status": "completed", "reference_number": ref,
        "payment_date": payload.payment_date or now.date().isoformat(),
        "notes": payload.notes, "idempotency_key": payload.idempotency_key,
        "recorded_by": ObjectId(actor.id), "recorded_by_name": actor.name, "paid_at": now,
    }
    res = await database.payments.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit(database, "payment.recorded", "payment", f"Recorded ₹{payload.amount_paise / 100:.2f} ({payload.method}) for invoice {bill.get('invoice_number', bill_id)}", str(res.inserted_id), actor, {"bill_id": bill_id, "new_balance_paise": new_balance})
    return _pay_view(doc)


async def list_payments(
    database: AsyncDatabase,
    bill_id: str | None = None,
    farmer_id: str | None = None,
    village: str | None = None,
    method: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict]:
    query: dict = {}
    if bill_id:
        query["bill_id"] = _oid(bill_id, "INVALID_BILL_ID", "Bill ID is invalid.")
    if farmer_id:
        query["farmer_id"] = _oid(farmer_id, "INVALID_FARMER_ID", "Farmer ID is invalid.")
    if method:
        query["method"] = method
    docs = await database.payments.find(query).sort("paid_at", -1).to_list(length=500)
    farmers = await database.farmers.find({}, {"name": 1, "village": 1}).to_list(length=5000)
    f_map = {str(f["_id"]): f for f in farmers}
    results = []
    for d in docs:
        view = _pay_view(d)
        farmer = f_map.get(view["farmer_id"], {})
        view["farmer_name"] = farmer.get("name", "Unknown")
        view["village"] = farmer.get("village", "Unknown")
        p_date = view.get("payment_date") or str(view.get("paid_at", ""))[:10]
        if village and view["village"].strip().casefold() != village.strip().casefold():
            continue
        if start_date and p_date < start_date:
            continue
        if end_date and p_date > end_date:
            continue
        results.append(view)
    return results


async def get_receivables(database: AsyncDatabase) -> dict:
    all_bills = await database.bills.find({}).to_list(length=5000)
    farmers = await database.farmers.find({}, {"name": 1, "mobile": 1, "village": 1}).to_list(length=5000)
    payments = await database.payments.find({}).to_list(length=5000)
    farmer_map = {str(f["_id"]): f for f in farmers}
    by_village: dict[str, int] = {}
    by_farmer: dict[str, dict] = {}
    items = []
    total_due = 0
    total_issued = 0
    partially_paid = 0
    fully_paid = 0
    draft_count = 0
    for bill in all_bills:
        st = bill.get("status")
        if st == "draft":
            draft_count += 1
            continue
        if st == "cancelled":
            continue
        total_issued += 1
        view = _bill_view(bill)
        if st == "partially_paid":
            partially_paid += 1
        elif st == "paid":
            fully_paid += 1
            continue
        due = int(view["balance_paise"] or 0)
        if due <= 0:
            continue
        farmer = farmer_map.get(view["farmer_id"], {})
        village = farmer.get("village") or "Unknown"
        farmer_name = farmer.get("name", "Unknown")
        by_village[village] = by_village.get(village, 0) + due
        fb = by_farmer.setdefault(view["farmer_id"], {"farmer_id": view["farmer_id"], "farmer_name": farmer_name, "village": village, "outstanding_paise": 0, "invoice_count": 0})
        fb["outstanding_paise"] += due
        fb["invoice_count"] += 1
        total_due += due
        items.append({**view, "farmer_name": farmer_name, "farmer_mobile": farmer.get("mobile", ""), "village": village})
    total_collected = sum(int(p.get("amount_paise", 0)) for p in payments if p.get("status", "completed") == "completed")
    village_dues = sorted([{"village": k, "outstanding_paise": v} for k, v in by_village.items()], key=lambda x: -x["outstanding_paise"])
    farmer_dues = sorted(by_farmer.values(), key=lambda x: -x["outstanding_paise"])
    return {
        "total_issued_count": total_issued,
        "draft_count": draft_count,
        "partially_paid_count": partially_paid,
        "fully_paid_count": fully_paid,
        "total_outstanding_paise": total_due,
        "total_collected_paise": total_collected,
        "count": len(items),
        "by_village": village_dues,
        "by_farmer": farmer_dues,
        "invoices": items,
    }


async def send_payment_reminder(database: AsyncDatabase, bill_id: str, actor: CurrentUser) -> dict:
    bill_oid = _oid(bill_id, "INVALID_BILL_ID", "Bill ID is invalid.")
    bill = await database.bills.find_one({"_id": bill_oid})
    if bill is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Bill was not found."})
    farmer = await database.farmers.find_one({"_id": bill["farmer_id"]})
    due_rupees = max(0, int(bill.get("amount_paise", 0)) - int(bill.get("paid_paise", 0))) / 100
    inv = bill.get("invoice_number") or bill_id[:8]
    name = farmer.get("name", "किसान") if farmer else "किसान"
    mobile = farmer.get("mobile") if farmer else None
    msg = f"नमस्ते {name} जी, धरती एग्री रेंटल्स का बिल ({inv}) बकाया राशि ₹{due_rupees:.2f} लंबित है। कृपया शीघ्र भुगतान करें।"
    doc = {
        "event_type": "payment_reminder", "recipient_mobile": mobile, "language": "hi",
        "channel": "whatsapp_click_to_chat", "message": msg,
        "whatsapp_url": _whatsapp_link(mobile, msg) if mobile else None,
        "delivery_status": "ready_for_preview" if mobile else "missing_recipient",
        "related_entity_type": "bill", "related_entity_id": bill_id,
        "created_at": datetime.now(timezone.utc),
    }
    res = await database.notification_outbox.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit(database, "payment.reminder_queued", "bill", f"Queued payment reminder for invoice {inv}", bill_id, actor)
    return serialize_document(doc)


async def render_invoice_html(database: AsyncDatabase, bill_id: str) -> str:
    bill_oid = _oid(bill_id, "INVALID_BILL_ID", "Bill ID is invalid.")
    bill = await database.bills.find_one({"_id": bill_oid})
    if bill is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Bill was not found."})
    farmer = await database.farmers.find_one({"_id": bill["farmer_id"]}) or {}
    payments = await database.payments.find({"bill_id": bill_oid, "status": {"$ne": "failed"}}).sort("paid_at", 1).to_list(length=100)
    return build_invoice_html(_bill_view(bill), farmer, payments)


async def render_payment_receipt_html(database: AsyncDatabase, payment_id: str) -> str:
    pay_oid = _oid(payment_id, "INVALID_PAYMENT_ID", "Payment ID is invalid.")
    payment = await database.payments.find_one({"_id": pay_oid})
    if payment is None:
        raise HTTPException(status_code=404, detail={"code": "PAYMENT_NOT_FOUND", "message": "Payment was not found."})
    bill = await database.bills.find_one({"_id": payment["bill_id"]}) or {}
    farmer = await database.farmers.find_one({"_id": payment["farmer_id"]}) or {}
    return build_payment_receipt_html(_pay_view(payment), bill, farmer)
