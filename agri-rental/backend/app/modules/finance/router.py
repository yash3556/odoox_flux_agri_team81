from datetime import datetime, timezone
from typing import Annotated, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import log_audit
from app.core.database import get_database, serialize_document
from app.core.permissions import CurrentUser, require_roles

router = APIRouter(prefix="/finance", tags=["finance"])
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]
OpReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner", "operator"))]


class ExpenseCreate(BaseModel):
    category: Literal["fuel", "maintenance", "salary", "loan_emi", "spare_parts", "office", "insurance", "other"]
    description: str = Field(min_length=2, max_length=300)
    amount_paise: int = Field(gt=0, le=100_000_000_000)
    expense_date: str
    machine_id: str | None = None
    vendor: str | None = Field(default=None, max_length=120)
    payment_method: Literal["cash", "upi", "bank_transfer"] = "cash"
    notes: str | None = Field(default=None, max_length=500)


class AttendanceCreate(BaseModel):
    operator_id: str
    day: str
    status: Literal["present", "absent", "half_day", "leave"]
    hours_worked: float = Field(default=8.0, ge=0, le=24)
    notes: str | None = Field(default=None, max_length=300)


class WageRecordCreate(BaseModel):
    operator_id: str
    period: str = Field(min_length=4, max_length=20)
    days_worked: float = Field(default=0, ge=0, le=31)
    earned_paise: int = Field(ge=0, le=100_000_000)
    advance_paise: int = Field(default=0, ge=0, le=100_000_000)
    deductions_paise: int = Field(default=0, ge=0, le=100_000_000)
    paid_paise: int = Field(default=0, ge=0, le=100_000_000)
    notes: str | None = Field(default=None, max_length=300)


class LoanCreate(BaseModel):
    lender_name: str = Field(min_length=2, max_length=160)
    machine_id: str | None = None
    principal_paise: int = Field(gt=0, le=100_000_000_000)
    annual_interest_rate: float = Field(ge=0, le=60)
    tenure_months: int = Field(ge=1, le=360)
    emi_amount_paise: int | None = Field(default=None, gt=0)
    start_date: str
    notes: str | None = Field(default=None, max_length=500)


def _oid(v: str) -> ObjectId:
    try:
        return ObjectId(v)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_ID", "message": "Invalid ID."}) from None


def _clean(doc: dict, *keys: str) -> dict:
    r = serialize_document(doc)
    for k in keys:
        if r.get(k) is not None:
            r[k] = str(r[k])
    return r


@router.get("/expenses")
async def list_expenses(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser, category: str | None = Query(default=None)) -> list[dict]:
    query = {"category": category} if category else {}
    docs = await database.expenses.find(query).sort("expense_date", -1).to_list(length=500)
    return [_clean(d, "machine_id", "recorded_by") for d in docs]


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
async def create_expense(payload: ExpenseCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser) -> dict:
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "machine_id": _oid(payload.machine_id) if payload.machine_id else None, "recorded_by": ObjectId(user.id), "created_at": now}
    res = await database.expenses.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit(database, "expense.created", "expense", f"Expense {payload.category}: ₹{payload.amount_paise/100:.2f}", str(res.inserted_id), user)
    return _clean(doc, "machine_id", "recorded_by")


@router.get("/attendance")
async def list_attendance(database: Annotated[AsyncDatabase, Depends(get_database)], user: OpReadUser, operator_id: str | None = Query(default=None)) -> list[dict]:
    target = operator_id
    if user.role == "operator":
        if not user.operator_id:
            return []
        target = user.operator_id
    query = {"operator_id": _oid(target)} if target else {}
    docs = await database.operator_attendance.find(query).sort("day", -1).to_list(length=500)
    return [_clean(d, "operator_id") for d in docs]


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
async def mark_attendance(payload: AttendanceCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser) -> dict:
    op_oid = _oid(payload.operator_id)
    now = datetime.now(timezone.utc)
    await database.operator_attendance.update_one(
        {"operator_id": op_oid, "day": payload.day},
        {"$set": {**payload.model_dump(), "operator_id": op_oid, "recorded_by": user.id, "updated_at": now}},
        upsert=True,
    )
    doc = await database.operator_attendance.find_one({"operator_id": op_oid, "day": payload.day})
    return _clean(doc, "operator_id")


@router.get("/payroll")
async def list_payroll(database: Annotated[AsyncDatabase, Depends(get_database)], user: OpReadUser, operator_id: str | None = Query(default=None)) -> list[dict]:
    target = operator_id
    if user.role == "operator":
        if not user.operator_id:
            return []
        target = user.operator_id
    query = {"operator_id": _oid(target)} if target else {}
    docs = await database.operator_wages.find(query).sort("created_at", -1).to_list(length=500)
    out = []
    for d in docs:
        item = _clean(d, "operator_id")
        item["outstanding_paise"] = max(0, int(item.get("earned_paise", 0)) - int(item.get("advance_paise", 0)) - int(item.get("deductions_paise", 0)) - int(item.get("paid_paise", 0)))
        out.append(item)
    return out


@router.post("/payroll", status_code=status.HTTP_201_CREATED)
async def create_payroll_record(payload: WageRecordCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser) -> dict:
    op_oid = _oid(payload.operator_id)
    op = await database.operators.find_one({"_id": op_oid})
    if op is None:
        raise HTTPException(status_code=404, detail={"code": "OPERATOR_NOT_FOUND", "message": "Operator not found."})
    now = datetime.now(timezone.utc)
    net_due = max(0, payload.earned_paise - payload.advance_paise - payload.deductions_paise - payload.paid_paise)
    doc = {**payload.model_dump(), "operator_id": op_oid, "operator_name": op["name"], "outstanding_paise": net_due, "status": "paid" if net_due == 0 else "pending", "created_at": now, "updated_at": now}
    res = await database.operator_wages.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit(database, "payroll.created", "operator_wage", f"Payroll {payload.period} for {op['name']}: earned ₹{payload.earned_paise/100:.2f}", str(res.inserted_id), user)
    return _clean(doc, "operator_id")


@router.get("/loans")
async def list_loans(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser) -> list[dict]:
    docs = await database.loans.find({}).sort("created_at", -1).to_list(length=200)
    return [_clean(d, "machine_id") for d in docs]


@router.post("/loans", status_code=status.HTTP_201_CREATED)
async def create_loan(payload: LoanCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser) -> dict:
    r = (payload.annual_interest_rate / 100.0) / 12.0
    n = payload.tenure_months
    if payload.emi_amount_paise:
        emi = payload.emi_amount_paise
    elif r == 0:
        emi = round(payload.principal_paise / n)
    else:
        emi = round(payload.principal_paise * r * ((1 + r) ** n) / (((1 + r) ** n) - 1))
    now = datetime.now(timezone.utc)
    schedule = [{"installment": i, "amount_paise": emi, "status": "pending", "paid_at": None} for i in range(1, n + 1)]
    doc = {
        **payload.model_dump(), "machine_id": _oid(payload.machine_id) if payload.machine_id else None,
        "emi_amount_paise": emi, "paid_emis": 0, "remaining_balance_paise": emi * n,
        "emi_schedule": schedule, "status": "active", "created_at": now, "updated_at": now,
    }
    res = await database.loans.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit(database, "loan.created", "loan", f"Created loan from {payload.lender_name} for ₹{payload.principal_paise/100:.2f}", str(res.inserted_id), user)
    return _clean(doc, "machine_id")


@router.post("/loans/{loan_id}/pay-emi")
async def pay_loan_emi(database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser, loan_id: str = Path(min_length=1, max_length=50)) -> dict:
    oid = _oid(loan_id)
    loan = await database.loans.find_one({"_id": oid})
    if loan is None:
        raise HTTPException(status_code=404, detail={"code": "LOAN_NOT_FOUND", "message": "Loan not found."})
    schedule = list(loan.get("emi_schedule", []))
    target = next((item for item in schedule if item["status"] == "pending"), None)
    if target is None:
        raise HTTPException(status_code=409, detail={"code": "LOAN_CLOSED", "message": "All EMIs have already been paid."})
    now = datetime.now(timezone.utc)
    target["status"] = "paid"
    target["paid_at"] = now.isoformat()
    paid_count = sum(1 for item in schedule if item["status"] == "paid")
    remaining = sum(int(item["amount_paise"]) for item in schedule if item["status"] == "pending")
    new_status = "closed" if remaining == 0 else "active"
    await database.loans.update_one({"_id": oid}, {"$set": {"emi_schedule": schedule, "paid_emis": paid_count, "remaining_balance_paise": remaining, "status": new_status, "updated_at": now}})
    await log_audit(database, "loan.emi_paid", "loan", f"Paid EMI #{target['installment']} for {loan['lender_name']}", loan_id, user)
    return _clean(await database.loans.find_one({"_id": oid}), "machine_id")
