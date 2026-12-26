import asyncio
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from bson import ObjectId
from fastapi import HTTPException

from app.core.permissions import CurrentUser
from app.modules.billing.gateway_service import (
    create_gateway_order,
    settle_verified_gateway_payment,
    verify_razorpay_signature,
    verify_razorpay_webhook,
)
from app.modules.billing.payment_links import (
    create_invoice_link,
    resolve_invoice_link,
    revoke_invoice_links,
)
from app.modules.billing.payments_service import get_receivables, record_payment
from app.modules.billing.schemas import PaymentCreate
from test_new_modules import _MemCollection, _fake_db


def _extend_db():
    db = _fake_db()
    db.invoice_links = _MemCollection()
    db.gateway_orders = _MemCollection()

    async def update_many(query, update):
        count = 0
        for doc in db.invoice_links.docs:
            if all(doc.get(k) == v for k, v in query.items()):
                doc.update(update.get("$set", {}))
                count += 1
        return SimpleNamespace(modified_count=count)

    db.invoice_links.update_many = update_many
    return db


def test_complete_1710_seed_drill_invoice_link_partial_final_and_security() -> None:
    db = _extend_db()
    farmer_id = ObjectId()
    bill_id = ObjectId()
    admin = CurrentUser(id=str(ObjectId()), name="Admin", phone="9000000001", role="admin")
    asyncio.run(db.farmers.insert_one({"_id": farmer_id, "name": "Yash Kushwaha", "mobile": "9935630224", "village": "Palampur"}))
    asyncio.run(db.bills.insert_one({
        "_id": bill_id, "invoice_number": "DAR-2026-0001", "farmer_id": farmer_id,
        "rental_type": "seed_drill", "machine_ids": [], "rate_paise": 90_000,
        "rate_basis": "per_acre", "actual_area_acres": 1.9, "subtotal_paise": 171_000,
        "amount_paise": 171_000, "paid_paise": 0, "balance_paise": 171_000,
        "status": "draft", "payment_status": "unpaid", "created_at": datetime.now(timezone.utc),
    }))

    # 1. Draft invoice CANNOT have a payment link or receive payment!
    with pytest.raises(HTTPException) as err_link:
        asyncio.run(create_invoice_link(db, str(bill_id), admin))
    assert err_link.value.status_code == 409
    with pytest.raises(HTTPException) as err_pay:
        asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=100_000, method="cash"), admin))
    assert err_pay.value.status_code == 409

    # 2. Issue invoice (draft -> due)
    asyncio.run(db.bills.update_one({"_id": bill_id}, {"$set": {"status": "due", "issued_at": datetime.now(timezone.utc)}}))

    # 3. Generate secure link — token is hashed in DB (never plaintext!)
    link = asyncio.run(create_invoice_link(db, str(bill_id), admin))
    assert "/invoice/" in link["url"]
    stored = db.invoice_links.docs[0]
    assert stored["token_hash"] != link["token"]
    assert stored["token_hash"] == hashlib.sha256(link["token"].encode()).hexdigest()

    # 4. Resolve public invoice — safe data only (no farmer mobile leaked!)
    resolved = asyncio.run(resolve_invoice_link(db, link["token"]))
    assert resolved["farmer_name"] == "Yash Kushwaha"
    assert resolved["invoice"]["amount_paise"] == 171_000
    assert "mobile" not in resolved

    # 5. Gateway order fails truthfully with 503 when Razorpay secrets are not configured
    with pytest.raises(HTTPException) as err_gw:
        asyncio.run(create_gateway_order(db, resolved["invoice"], 100_000))
    assert err_gw.value.status_code == 503

    # 6. Razorpay HMAC signature verification (valid vs tampered)
    secret = "test_secret_key_for_unit_tests_1234"
    sig = hmac.new(secret.encode(), b"order_1|pay_1", hashlib.sha256).hexdigest()
    assert verify_razorpay_signature("order_1", "pay_1", sig, secret) is True
    assert verify_razorpay_signature("order_1", "pay_1", "tampered", secret) is False
    body = b'{"event":"payment.captured"}'
    wh_sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_razorpay_webhook(body, wh_sig, secret) is True
    assert verify_razorpay_webhook(body, "bad_sig", secret) is False

    # 7. Partial verified payment: ₹1,710 - ₹1,000 = ₹710 (partially_paid)
    p1 = asyncio.run(settle_verified_gateway_payment(db, str(bill_id), "order_1", "pay_1", 100_000, "razorpay_checkout"))
    assert p1["duplicate"] is False
    assert p1["balance_paise"] == 71_000
    assert p1["invoice_status"] == "partially_paid"

    # 8. Duplicate webhook replay for pay_1 MUST NOT double-count!
    dup = asyncio.run(settle_verified_gateway_payment(db, str(bill_id), "order_1", "pay_1", 100_000, "razorpay_webhook"))
    assert dup["duplicate"] is True
    rec_mid = asyncio.run(get_receivables(db))
    assert rec_mid["total_collected_paise"] == 100_000
    assert rec_mid["total_outstanding_paise"] == 71_000
    assert rec_mid["partially_paid_count"] == 1
    assert rec_mid["by_farmer"][0]["outstanding_paise"] == 71_000

    # 9. Final payment: ₹710 -> Paid, balance ₹0
    p2 = asyncio.run(settle_verified_gateway_payment(db, str(bill_id), "order_2", "pay_2", 71_000, "razorpay_checkout"))
    assert p2["balance_paise"] == 0
    assert p2["invoice_status"] == "paid"
    rec_done = asyncio.run(get_receivables(db))
    assert rec_done["total_collected_paise"] == 171_000
    assert rec_done["total_outstanding_paise"] == 0
    assert rec_done["fully_paid_count"] == 1

    # 10. Revoked link returns 410 Gone
    asyncio.run(revoke_invoice_links(db, str(bill_id), admin))
    with pytest.raises(HTTPException) as err_rev:
        asyncio.run(resolve_invoice_link(db, link["token"]))
    assert err_rev.value.status_code == 410
