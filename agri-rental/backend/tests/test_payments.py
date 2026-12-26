import asyncio
from datetime import datetime, timezone

import pytest
from bson import ObjectId
from fastapi import HTTPException

from app.core.permissions import CurrentUser
from app.modules.billing.payments_service import (
    get_receivables,
    list_payments,
    record_payment,
)
from app.modules.billing.schemas import PaymentCreate
from test_new_modules import _fake_db


def _seed_bill(db, amount_paise: int = 300_000, village: str = "Sanwer"):
    farmer_id = ObjectId()
    bill_id = ObjectId()
    asyncio.run(db.farmers.insert_one({"_id": farmer_id, "name": "Harish Patel", "mobile": "9826020001", "village": village}))
    asyncio.run(db.bills.insert_one({
        "_id": bill_id, "invoice_number": "DAR-2026-0001", "farmer_id": farmer_id,
        "rental_type": "tractor_rotavator", "rate_paise": 100_000, "rate_basis": "per_hour",
        "amount_paise": amount_paise, "paid_paise": 0, "balance_paise": amount_paise,
        "payment_status": "unpaid", "status": "due", "created_at": datetime.now(timezone.utc),
    }))
    return bill_id, farmer_id


def test_full_partial_remaining_payment_and_village_dues() -> None:
    db = _fake_db()
    bill_id, _ = _seed_bill(db, amount_paise=300_000, village="Sanwer")
    actor = CurrentUser(id=str(ObjectId()), name="Admin", phone="9000000001", role="admin")

    # Partial payment
    p1 = asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=100_000, method="upi", reference_number="UTR1", idempotency_key="k1"), actor))
    assert p1["receipt_number"].startswith("RCP-")
    assert p1["status"] == "completed"
    rec1 = asyncio.run(get_receivables(db))
    assert rec1["total_outstanding_paise"] == 200_000
    assert rec1["total_collected_paise"] == 100_000
    assert rec1["by_village"] == [{"village": "Sanwer", "outstanding_paise": 200_000}]

    # Duplicate idempotency key returns original receipt without double-counting!
    p1_dup = asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=100_000, method="upi", idempotency_key="k1"), actor))
    assert p1_dup["id"] == p1["id"]
    assert asyncio.run(get_receivables(db))["total_collected_paise"] == 100_000

    # Duplicate reference on same invoice rejected with 409
    with pytest.raises(HTTPException) as dup_err:
        asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=50_000, method="upi", reference_number="UTR1"), actor))
    assert dup_err.value.status_code == 409

    # Overpayment rejected with 422
    with pytest.raises(HTTPException) as over_err:
        asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=250_000, method="cash"), actor))
    assert over_err.value.status_code == 422

    # Remaining balance pays invoice in full
    p2 = asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=200_000, method="bank_transfer", reference_number="UTR2"), actor))
    assert p2["receipt_number"] != p1["receipt_number"]
    bill_final = asyncio.run(db.bills.find_one({"_id": bill_id}))
    assert bill_final["status"] == "paid"
    assert bill_final["payment_status"] == "paid"
    assert bill_final["balance_paise"] == 0

    rec_final = asyncio.run(get_receivables(db))
    assert rec_final["total_outstanding_paise"] == 0
    assert rec_final["total_collected_paise"] == 300_000
    assert rec_final["by_village"] == []

    # Filtering payment history by village & method works
    assert len(asyncio.run(list_payments(db, village="Sanwer", method="upi"))) == 1
    assert len(asyncio.run(list_payments(db, village="Depalpur"))) == 0


def test_unverified_online_payment_rejected_and_not_counted() -> None:
    db = _fake_db()
    bill_id, _ = _seed_bill(db, amount_paise=150_000)
    actor = CurrentUser(id=str(ObjectId()), name="Admin", phone="9000000001", role="admin")

    with pytest.raises(HTTPException) as err:
        asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=150_000, method="online", gateway_status="failed"), actor))
    assert err.value.status_code == 422
    assert err.value.detail["code"] == "ONLINE_PAYMENT_NOT_VERIFIED"

    bill_after = asyncio.run(db.bills.find_one({"_id": bill_id}))
    assert bill_after["paid_paise"] == 0
    assert bill_after["balance_paise"] == 150_000
    assert asyncio.run(get_receivables(db))["total_collected_paise"] == 0
