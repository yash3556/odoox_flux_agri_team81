import hashlib
import hmac
from datetime import datetime, timezone

import httpx
from bson import ObjectId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import log_audit
from app.core.config import get_settings
from app.modules.billing.payments_service import _next_receipt_number


def verify_razorpay_signature(order_id: str, payment_id: str, signature: str, secret: str) -> bool:
    payload = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def verify_razorpay_webhook(raw_body: bytes, signature: str, webhook_secret: str) -> bool:
    expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


async def create_gateway_order(database: AsyncDatabase, bill: dict, amount_paise: int) -> dict:
    if bill["status"] == "draft":
        raise HTTPException(status_code=409, detail={"code": "INVOICE_NOT_ISSUED", "message": "Draft invoices cannot be paid until issued."})
    if bill["status"] in {"paid", "cancelled"}:
        raise HTTPException(status_code=409, detail={"code": "BILL_NOT_PAYABLE", "message": "This invoice is already paid or cancelled."})
    balance = int(bill.get("balance_paise") or 0)
    if amount_paise <= 0 or amount_paise > balance:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PAYMENT_AMOUNT", "message": f"Amount must be between ₹0.01 and ₹{balance / 100:.2f}."})
    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "GATEWAY_NOT_CONFIGURED",
                "message": "Online payment gateway (Razorpay) is not configured yet. Configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET or pay via UPI/bank/cash and notify Dharti staff.",
            },
        )
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            "https://api.razorpay.com/v1/orders",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret.get_secret_value()),
            json={
                "amount": amount_paise,
                "currency": "INR",
                "receipt": bill.get("invoice_number") or bill["id"][:20],
                "notes": {"bill_id": bill["id"]},
            },
        )
    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail={"code": "GATEWAY_ORDER_FAILED", "message": "Could not create Razorpay order."})
    order = resp.json()
    now = datetime.now(timezone.utc)
    if hasattr(database, "gateway_orders"):
        await database.gateway_orders.insert_one({
            "order_id": order["id"],
            "bill_id": ObjectId(bill["id"]),
            "farmer_id": ObjectId(bill["farmer_id"]),
            "amount_paise": amount_paise,
            "currency": "INR",
            "status": "created",
            "created_at": now,
        })
    return {
        "order_id": order["id"],
        "amount_paise": amount_paise,
        "currency": "INR",
        "key_id": settings.razorpay_key_id,
    }


async def settle_verified_gateway_payment(
    database: AsyncDatabase,
    bill_id: str,
    order_id: str,
    payment_id: str,
    amount_paise: int,
    source: str = "razorpay_checkout",
) -> dict:
    # Idempotency guard: never record duplicate payment or webhook!
    existing = await database.payments.find_one({"reference_number": payment_id, "status": "completed"})
    if existing is not None:
        return {
            "duplicate": True,
            "receipt_number": existing.get("receipt_number"),
            "status": "completed",
            "amount_paise": int(existing.get("amount_paise", 0)),
        }
    bill_oid = ObjectId(bill_id)
    bill = await database.bills.find_one({"_id": bill_oid})
    if bill is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Invoice not found."})
    if bill.get("status") == "draft":
        raise HTTPException(status_code=409, detail={"code": "INVOICE_NOT_ISSUED", "message": "Draft invoices cannot be paid."})
    total = int(bill.get("amount_paise", 0))
    paid = int(bill.get("paid_paise", 0))
    remaining = total - paid
    if amount_paise > remaining:
        raise HTTPException(status_code=422, detail={"code": "OVERPAYMENT_NOT_ALLOWED", "message": "Payment exceeds remaining balance."})

    now = datetime.now(timezone.utc)
    receipt_no = await _next_receipt_number(database)
    new_paid = paid + amount_paise
    new_balance = total - new_paid
    payment_status = "paid" if new_balance == 0 else "partially_paid"
    updated = await database.bills.find_one_and_update(
        {"_id": bill_oid, "paid_paise": paid if "paid_paise" in bill else {"$exists": False}},
        {"$set": {"paid_paise": new_paid, "balance_paise": new_balance, "payment_status": payment_status, "status": payment_status, "updated_at": now}},
    )
    if updated is None:
        raise HTTPException(status_code=409, detail={"code": "BILL_CONCURRENCY_CONFLICT", "message": "Invoice balance changed concurrently; retry."})
    doc = {
        "receipt_number": receipt_no,
        "bill_id": bill_oid,
        "invoice_number": bill.get("invoice_number"),
        "farmer_id": bill["farmer_id"],
        "amount_paise": amount_paise,
        "method": "online",
        "status": "completed",
        "reference_number": payment_id,
        "gateway_order_id": order_id,
        "gateway_source": source,
        "payment_date": now.date().isoformat(),
        "notes": f"Verified via {source}",
        "recorded_by": bill["farmer_id"],
        "recorded_by_name": "Razorpay Verified Gateway",
        "paid_at": now,
    }
    res = await database.payments.insert_one(doc)
    if hasattr(database, "gateway_orders"):
        await database.gateway_orders.update_one({"order_id": order_id}, {"$set": {"status": "paid", "payment_id": payment_id, "paid_at": now}})
    if hasattr(database, "audit_logs"):
        await log_audit(database, "payment.gateway_verified", "payment", f"Verified online ₹{amount_paise/100:.2f} ({payment_id}) for {bill.get('invoice_number', bill_id)}", str(res.inserted_id), None)
    return {
        "duplicate": False,
        "receipt_number": receipt_no,
        "status": "completed",
        "amount_paise": amount_paise,
        "balance_paise": new_balance,
        "invoice_status": payment_status,
    }
