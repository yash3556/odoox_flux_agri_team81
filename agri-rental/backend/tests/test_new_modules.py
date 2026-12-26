import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from bson import ObjectId
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.database import get_database
from app.core.permissions import CurrentUser
from app.core.security import create_access_token
from app.main import app
from app.modules.analytics.router import owner_overview
from app.modules.billing.payments_service import record_payment
from app.modules.billing.schemas import PaymentCreate
from app.modules.incidents.router import IncidentCreate, create_incident
from app.modules.subsidies.router import (
    ApplicationCreate,
    ApplicationUpdate,
    create_application,
    update_application,
)
from app.modules.tools.router import (
    ToolCheckoutCreate,
    ToolReturnCreate,
    checkout_tool,
    return_tool,
)


class _MemCursor:
    def __init__(self, docs: list[dict]) -> None:
        self._docs = list(docs)

    def sort(self, field: str, direction: int = 1):
        self._docs.sort(key=lambda d: str(d.get(field, "")), reverse=direction < 0)
        return self

    def skip(self, n: int):
        self._docs = self._docs[n:]
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: int = 100):
        return [dict(d) for d in self._docs[:length]]


def _match(doc: dict, query: dict) -> bool:
    for k, v in query.items():
        val = doc.get(k)
        if isinstance(v, dict):
            if "$in" in v and val not in v["$in"]:
                return False
            if "$ne" in v and val == v["$ne"]:
                return False
            if "$gte" in v and (val is None or val < v["$gte"]):
                return False
            if "$exists" in v and (k in doc) != v["$exists"]:
                return False
        elif val != v:
            return False
    return True


class _MemCollection:
    def __init__(self, seed: list[dict] | None = None) -> None:
        self.docs: list[dict] = [dict(d) for d in (seed or [])]

    async def find_one(self, query: dict):
        return next((dict(d) for d in self.docs if _match(d, query)), None)

    def find(self, query: dict | None = None, projection: dict | None = None):
        return _MemCursor([d for d in self.docs if _match(d, query or {})])

    async def count_documents(self, query: dict | None = None):
        return len([d for d in self.docs if _match(d, query or {})])

    async def insert_one(self, doc: dict):
        item = dict(doc)
        item.setdefault("_id", ObjectId())
        self.docs.append(item)
        return SimpleNamespace(inserted_id=item["_id"])

    async def update_one(self, query: dict, update: dict, upsert: bool = False):
        idx = next((i for i, d in enumerate(self.docs) if _match(d, query)), None)
        if idx is None:
            if not upsert:
                return SimpleNamespace(matched_count=0, modified_count=0)
            doc = dict(query)
            doc.setdefault("_id", ObjectId())
            doc.update(update.get("$setOnInsert", {}))
            doc.update(update.get("$set", {}))
            self.docs.append(doc)
            return SimpleNamespace(matched_count=1, modified_count=1)
        doc = self.docs[idx]
        doc.update(update.get("$set", {}))
        for k, v in update.get("$inc", {}).items():
            doc[k] = doc.get(k, 0) + v
        for k, v in update.get("$push", {}).items():
            doc.setdefault(k, []).append(v)
        return SimpleNamespace(matched_count=1, modified_count=1)

    async def find_one_and_update(self, query: dict, update: dict, upsert: bool = False, return_document=None):
        idx = next((i for i, d in enumerate(self.docs) if _match(d, query)), None)
        if idx is None:
            return None
        doc = self.docs[idx]
        doc.update(update.get("$set", {}))
        for k, v in update.get("$inc", {}).items():
            doc[k] = doc.get(k, 0) + v
        return dict(doc)


def _fake_db():
    cols = [
        "users", "farmers", "fields", "bills", "payments", "expenses",
        "fuel_refills", "maintenance_records", "operator_wages", "loans",
        "subsidy_schemes", "subsidy_applications", "machines", "operators",
        "jobs", "incidents", "tools", "tool_checkouts", "audit_logs",
        "schedule_state", "villages", "booking_requests", "notification_outbox",
    ]
    return SimpleNamespace(**{c: _MemCollection() for c in cols})


def test_partial_payment_and_overpayment_guard() -> None:
    db = _fake_db()
    bill_id = ObjectId()
    farmer_id = ObjectId()
    actor = CurrentUser(id=str(ObjectId()), name="Admin", phone="9999000001", role="admin")
    asyncio.run(db.bills.insert_one({
        "_id": bill_id, "invoice_number": "DAR-2026-0001", "farmer_id": farmer_id,
        "rental_type": "tractor_rotavator", "rate_paise": 100000, "rate_basis": "per_hour",
        "amount_paise": 300000, "paid_paise": 0, "balance_paise": 300000,
        "status": "due", "created_at": datetime.now(timezone.utc),
    }))
    p1 = asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=120000, method="upi"), actor))
    assert p1["amount_paise"] == 120000
    bill_after = asyncio.run(db.bills.find_one({"_id": bill_id}))
    assert bill_after["status"] == "partially_paid"
    assert bill_after["balance_paise"] == 180000
    with pytest.raises(HTTPException) as exc:
        asyncio.run(record_payment(db, str(bill_id), PaymentCreate(amount_paise=200000, method="cash"), actor))
    assert exc.value.status_code == 422


def test_subsidy_configurable_percent_and_separate_from_revenue() -> None:
    db = _fake_db()
    scheme_id = ObjectId()
    actor = CurrentUser(id=str(ObjectId()), name="Admin", phone="9999000001", role="admin")
    asyncio.run(db.subsidy_schemes.insert_one({
        "_id": scheme_id, "code": "SMAM", "name": "SMAM", "subsidy_type": "percentage",
        "subsidy_percent": 40.0, "max_amount_paise": 20000000,
    }))
    created = asyncio.run(create_application(
        ApplicationCreate(scheme_id=str(scheme_id), reference_number="APP-1", beneficiary_name="Dharti", purchase_cost_paise=10000000),
        db, actor,
    ))
    assert created["claimed_amount_paise"] == 4000000  # 40%
    updated = asyncio.run(update_application(
        ApplicationUpdate(status="approved", approved_amount_paise=3500000), db, actor, created["id"],
    ))
    assert updated["pending_amount_paise"] == 3500000
    assert updated["received_amount_paise"] == 0
    overview = asyncio.run(owner_overview(db, actor))
    assert overview["financials"]["billed_revenue_paise"] == 0  # Subsidy NOT mixed in!
    assert overview["subsidies_separate"]["approved_paise"] == 3500000
    assert overview["subsidies_separate"]["received_paise"] == 0


def test_tool_checkout_prevents_oversell_and_settles_deposit() -> None:
    db = _fake_db()
    tool_id = ObjectId()
    farmer_id = ObjectId()
    actor = CurrentUser(id=str(ObjectId()), name="Admin", phone="9999000001", role="admin")
    asyncio.run(db.tools.insert_one({
        "_id": tool_id, "code": "TL-01", "name": "Sprayer", "total_quantity": 2,
        "available_quantity": 2, "rented_quantity": 0, "daily_rate_paise": 30000,
        "deposit_paise": 50000, "overdue_fee_per_day_paise": 30000, "is_active": True,
    }))
    asyncio.run(db.farmers.insert_one({"_id": farmer_id, "name": "Harish"}))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(checkout_tool(ToolCheckoutCreate(tool_id=str(tool_id), farmer_id=str(farmer_id), quantity=3, expected_return_date="2026-12-30"), db, actor))
    assert exc.value.status_code == 409
    co = asyncio.run(checkout_tool(ToolCheckoutCreate(tool_id=str(tool_id), farmer_id=str(farmer_id), quantity=2, expected_return_date="2026-12-30"), db, actor))
    assert co["deposit_collected_paise"] == 100000
    ret = asyncio.run(return_tool(ToolReturnCreate(damage_deduction_paise=20000, actual_return_date=co["checkout_date"]), db, actor, co["id"]))
    assert ret["deposit_refund_paise"] == 80000
    tool_after = asyncio.run(db.tools.find_one({"_id": tool_id}))
    assert tool_after["available_quantity"] == 2


def test_breakdown_quarantines_machine_and_unauthorized_rejected() -> None:
    db = _fake_db()
    m_id = ObjectId()
    actor = CurrentUser(id=str(ObjectId()), name="Op", phone="9826010001", role="operator", operator_id=str(ObjectId()))
    asyncio.run(db.machines.insert_one({"_id": m_id, "code": "TR-01", "name": "Tractor 1", "availability_status": "available"}))
    asyncio.run(db.schedule_state.insert_one({"_id": "dharti-resource-schedule", "version": 0, "reservations": []}))
    inc = asyncio.run(create_incident(IncidentCreate(machine_id=str(m_id), description="Hydraulic pipe burst"), db, actor))
    assert inc["status"] == "open"
    m_after = asyncio.run(db.machines.find_one({"_id": m_id}))
    assert m_after["availability_status"] == "breakdown"

    op_user_id = ObjectId()
    asyncio.run(db.users.insert_one({"_id": op_user_id, "name": "Op", "phone": "9826010001", "role": "operator", "is_active": True, "operator_id": ObjectId()}))
    app.dependency_overrides[get_database] = lambda: db
    try:
        client = TestClient(app)
        token = create_access_token(str(op_user_id), "operator")
        resp = client.get("/api/v1/analytics/owner-overview", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 403
        unauth = client.get("/api/v1/machines")
        assert unauth.status_code == 401
    finally:
        app.dependency_overrides.clear()
