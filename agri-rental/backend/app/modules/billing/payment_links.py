import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import log_audit
from app.core.config import get_settings
from app.core.permissions import CurrentUser
from app.modules.billing.service import _bill_view, get_bill
from app.modules.notifications.service import _whatsapp_link


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def is_gateway_configured() -> bool:
    s = get_settings()
    return bool(s.razorpay_key_id and s.razorpay_key_secret and s.razorpay_key_secret.get_secret_value())


async def create_invoice_link(
    database: AsyncDatabase,
    bill_id: str,
    actor: CurrentUser | None = None,
    expires_hours: int | None = None,
) -> dict:
    bill = await get_bill(database, bill_id)
    if bill["status"] == "draft":
        raise HTTPException(
            status_code=409,
            detail={"code": "INVOICE_NOT_ISSUED", "message": "Issue the draft invoice before generating a payment link."},
        )
    if bill["status"] == "cancelled":
        raise HTTPException(
            status_code=409,
            detail={"code": "BILL_CANCELLED", "message": "Cannot create a payment link for a cancelled invoice."},
        )
    settings = get_settings()
    hours = expires_hours if expires_hours is not None else settings.invoice_link_expire_hours
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=max(1, min(hours, 720)))
    raw_token = secrets.token_urlsafe(32)
    doc = {
        "bill_id": ObjectId(bill_id),
        "farmer_id": ObjectId(bill["farmer_id"]),
        "token_hash": _hash_token(raw_token),
        "revoked": False,
        "expires_at": expires_at,
        "created_by": actor.id if actor else "system",
        "created_at": now,
    }
    res = await database.invoice_links.insert_one(doc)
    base = settings.public_app_url.rstrip("/")
    url = f"{base}/invoice/{raw_token}"

    farmer = await database.farmers.find_one({"_id": ObjectId(bill["farmer_id"])}) or {}
    mobile = farmer.get("mobile")
    inv_no = bill.get("invoice_number") or bill_id[:8]
    due = (bill.get("balance_paise") or 0) / 100
    name = farmer.get("name", "किसान")
    msg = f"नमस्ते {name} जी, धरती एग्री रेंटल्स का बिल {inv_no} (बकाया ₹{due:.2f}) देखें और भुगतान करें: {url}"
    wa_url = _whatsapp_link(mobile, msg) if mobile else None
    if hasattr(database, "notification_outbox"):
        await database.notification_outbox.insert_one({
            "event_type": "invoice_payment_link", "recipient_mobile": mobile, "language": "hi",
            "channel": "whatsapp_click_to_chat", "message": msg, "whatsapp_url": wa_url,
            "delivery_status": "ready_for_preview" if mobile else "missing_recipient",
            "related_entity_type": "bill", "related_entity_id": bill_id, "created_at": now,
        })
    if hasattr(database, "audit_logs"):
        await log_audit(database, "invoice.link_created", "bill", f"Created payment link for invoice {inv_no}", bill_id, actor)
    return {
        "token_id": str(res.inserted_id),
        "token": raw_token,
        "url": url,
        "whatsapp_url": wa_url,
        "expires_at": expires_at,
        "invoice_number": inv_no,
    }


async def revoke_invoice_links(database: AsyncDatabase, bill_id: str, actor: CurrentUser) -> dict:
    bill = await get_bill(database, bill_id)
    now = datetime.now(timezone.utc)
    result = await database.invoice_links.update_many(
        {"bill_id": ObjectId(bill_id), "revoked": False},
        {"$set": {"revoked": True, "revoked_at": now}},
    )
    if hasattr(database, "audit_logs"):
        await log_audit(database, "invoice.links_revoked", "bill", f"Revoked payment links for invoice {bill.get('invoice_number', bill_id)}", bill_id, actor)
    return {"revoked_count": getattr(result, "modified_count", 0)}


async def resolve_invoice_link(database: AsyncDatabase, raw_token: str) -> dict:
    if not raw_token or len(raw_token) < 16:
        raise HTTPException(status_code=404, detail={"code": "INVALID_LINK", "message": "Invoice link is invalid."})
    link = await database.invoice_links.find_one({"token_hash": _hash_token(raw_token)})
    if link is None:
        raise HTTPException(status_code=404, detail={"code": "LINK_NOT_FOUND", "message": "Invoice link was not found."})
    if link.get("revoked"):
        raise HTTPException(status_code=410, detail={"code": "LINK_REVOKED", "message": "This invoice link has been revoked."})
    exp = link.get("expires_at")
    if isinstance(exp, datetime):
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail={"code": "LINK_EXPIRED", "message": "This invoice link has expired. Ask Dharti staff for a new link."})

    bill_doc = await database.bills.find_one({"_id": link["bill_id"]})
    if bill_doc is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Invoice not found."})
    bill = _bill_view(bill_doc)
    farmer = await database.farmers.find_one({"_id": bill_doc["farmer_id"]}) or {}
    machine_labels = []
    if bill_doc.get("machine_ids") and hasattr(database, "machines"):
        m_docs = await database.machines.find({"_id": {"$in": list(bill_doc["machine_ids"])}}).to_list(length=20)
        machine_labels = [f"{m.get('code', '')} · {m.get('name', '')}".strip(" ·") for m in m_docs]
    pay_docs = await database.payments.find({"bill_id": bill_doc["_id"], "status": "completed"}).sort("paid_at", 1).to_list(length=50)
    payments = [
        {
            "receipt_number": p.get("receipt_number"),
            "amount_paise": int(p.get("amount_paise", 0)),
            "method": p.get("method"),
            "payment_date": p.get("payment_date") or str(p.get("paid_at", ""))[:10],
            "reference_number": p.get("reference_number"),
        }
        for p in pay_docs
    ]
    return {
        "invoice": {
            "id": bill["id"],
            "invoice_number": bill.get("invoice_number") or bill["id"][:8],
            "rental_type": bill["rental_type"],
            "rate_paise": bill["rate_paise"],
            "rate_basis": bill["rate_basis"],
            "meter_hours": bill.get("meter_hours"),
            "actual_area_acres": bill.get("actual_area_acres"),
            "subtotal_paise": bill.get("subtotal_paise"),
            "extra_charges_paise": bill.get("extra_charges_paise", 0),
            "discount_paise": bill.get("discount_paise", 0),
            "tax_paise": bill.get("tax_paise", 0),
            "amount_paise": bill["amount_paise"],
            "paid_paise": bill["paid_paise"],
            "balance_paise": bill["balance_paise"],
            "status": bill["status"],
            "payment_status": bill.get("payment_status", "unpaid"),
            "issued_at": bill.get("issued_at"),
            "created_at": bill["created_at"],
        },
        # Return only safe farmer display fields — never mobile/address/other farmers.
        "farmer_name": farmer.get("name", "Valued Farmer"),
        "village": farmer.get("village", ""),
        "machines": machine_labels,
        "payments": payments,
        "gateway_configured": is_gateway_configured(),
        "gateway_key_id": get_settings().razorpay_key_id if is_gateway_configured() else None,
        "expires_at": exp,
    }
