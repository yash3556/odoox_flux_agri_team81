import asyncio
from datetime import datetime, timezone

from bson import ObjectId

from app.core.permissions import CurrentUser
from app.modules.analytics.router import admin_summary, owner_overview
from test_new_modules import _fake_db


def test_draft_cancelled_and_failed_excluded_and_expenses_counted_once() -> None:
    db = _fake_db()
    actor = CurrentUser(id=str(ObjectId()), name="TEST-Admin", phone="9000000001", role="admin")
    now = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
    farmer_id = ObjectId()
    machine_id = ObjectId()

    asyncio.run(db.farmers.insert_one({"_id": farmer_id, "name": "TEST-Farmer", "village": "TEST-Sanwer"}))
    asyncio.run(db.machines.insert_one({"_id": machine_id, "code": "TEST-TR-1", "name": "TEST Tractor", "machine_type": "tractor", "is_active": True, "availability_status": "available"}))

    # 1. Draft invoice (₹5,000) — MUST NOT count as issued billed revenue
    asyncio.run(db.bills.insert_one({"_id": ObjectId(), "farmer_id": farmer_id, "machine_ids": [machine_id], "amount_paise": 500_000, "paid_paise": 0, "status": "draft", "created_at": now}))
    # 2. Cancelled invoice (₹2,000) — MUST NOT count as issued billed revenue
    asyncio.run(db.bills.insert_one({"_id": ObjectId(), "farmer_id": farmer_id, "machine_ids": [machine_id], "amount_paise": 200_000, "paid_paise": 0, "status": "cancelled", "created_at": now}))
    # 3. Issued partially paid invoice (₹3,000 total, ₹1,200 paid -> ₹1,800 outstanding)
    issued_id = ObjectId()
    asyncio.run(db.bills.insert_one({"_id": issued_id, "farmer_id": farmer_id, "machine_ids": [machine_id], "amount_paise": 300_000, "paid_paise": 120_000, "status": "partially_paid", "issued_at": now, "created_at": now}))

    # 4. Payments: ₹1,200 completed, ₹900 failed online (must NOT be counted!)
    asyncio.run(db.payments.insert_one({"_id": ObjectId(), "bill_id": issued_id, "farmer_id": farmer_id, "amount_paise": 120_000, "status": "completed", "payment_date": "2026-12-26", "paid_at": now}))
    asyncio.run(db.payments.insert_one({"_id": ObjectId(), "bill_id": issued_id, "farmer_id": farmer_id, "amount_paise": 90_000, "status": "failed", "payment_date": "2026-12-26", "paid_at": now}))

    # 5. Expenses counted once each across collections: 700 fuel + 500 maint + 400 other + 1000 wages = 2600
    asyncio.run(db.fuel_refills.insert_one({"_id": ObjectId(), "machine_id": machine_id, "cost_paise": 70_000, "refilled_at": now}))
    asyncio.run(db.maintenance_records.insert_one({"_id": ObjectId(), "machine_id": machine_id, "cost_paise": 50_000, "service_date": "2026-12-26"}))
    asyncio.run(db.expenses.insert_one({"_id": ObjectId(), "category": "office", "amount_paise": 40_000, "expense_date": "2026-12-26"}))
    asyncio.run(db.operator_wages.insert_one({"_id": ObjectId(), "period": "2026-12", "earned_paise": 100_000, "paid_paise": 50_000}))

    adm = asyncio.run(admin_summary(db, actor))
    own = asyncio.run(owner_overview(db, actor))

    assert adm["draft_invoices"] == 1
    assert adm["outstanding_invoices"] == 1
    assert adm["outstanding_amount_paise"] == 180_000
    assert adm["billed_revenue_paise"] == 300_000
    assert adm["collected_cash_paise"] == 120_000
    assert adm["total_expenses_paise"] == 260_000

    assert own["financials"]["billed_revenue_paise"] == 300_000
    assert own["financials"]["collected_cash_paise"] == 120_000
    assert own["financials"]["total_expenses_paise"] == 260_000
    assert own["financials"]["net_profit_paise"] == 40_000
    assert own["machinery"][0]["revenue_paise"] == 300_000

    # Admin & Owner monthly trend MUST match identically!
    assert adm["charts"]["monthly_trends"] == own["monthly_trends"]
    assert adm["charts"]["monthly_trends"] == [
        {"month": "2026-12", "revenue_paise": 300_000, "collected_paise": 120_000, "expense_paise": 260_000}
    ]
