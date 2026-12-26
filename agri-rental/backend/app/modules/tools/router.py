from datetime import date, datetime, timezone
from typing import Annotated, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.audit import log_audit
from app.core.database import get_database, serialize_document
from app.core.permissions import CurrentUser, require_roles

router = APIRouter(prefix="/tools", tags=["tools"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]


class ToolCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(default="general", max_length=60)
    total_quantity: int = Field(ge=0, le=10_000)
    daily_rate_paise: int = Field(ge=0, le=10_000_000)
    deposit_paise: int = Field(default=0, ge=0, le=10_000_000)
    overdue_fee_per_day_paise: int = Field(default=0, ge=0, le=10_000_000)
    condition: str = Field(default="good", max_length=40)


class ToolCheckoutCreate(BaseModel):
    tool_id: str
    farmer_id: str
    quantity: int = Field(ge=1, le=500)
    expected_return_date: str
    deposit_collected_paise: int | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=400)


class ToolReturnCreate(BaseModel):
    damage_notes: str | None = Field(default=None, max_length=400)
    damage_deduction_paise: int = Field(default=0, ge=0, le=10_000_000)
    actual_return_date: str | None = None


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


@router.get("")
async def list_tools(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser) -> list[dict]:
    docs = await database.tools.find({}).sort("code", 1).to_list(length=200)
    return [serialize_document(d) for d in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_tool(payload: ToolCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: StaffUser) -> dict:
    now = datetime.now(timezone.utc)
    doc = {
        **payload.model_dump(), "code": payload.code.strip().upper(),
        "available_quantity": payload.total_quantity, "rented_quantity": 0,
        "is_active": True, "created_at": now, "updated_at": now,
    }
    try:
        res = await database.tools.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail={"code": "TOOL_CODE_EXISTS", "message": "Tool code already exists."}) from None
    doc["_id"] = res.inserted_id
    await log_audit(database, "tool.created", "tool", f"Added tool {doc['name']} (qty {doc['total_quantity']})", str(res.inserted_id), user)
    return serialize_document(doc)


@router.get("/checkouts")
async def list_checkouts(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser, status_filter: Literal["out", "returned"] | None = Query(default=None, alias="status")) -> list[dict]:
    query = {"status": status_filter} if status_filter else {}
    docs = await database.tool_checkouts.find(query).sort("checked_out_at", -1).to_list(length=500)
    return [_clean(d, "tool_id", "farmer_id") for d in docs]


@router.post("/checkouts", status_code=status.HTTP_201_CREATED)
async def checkout_tool(payload: ToolCheckoutCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: StaffUser) -> dict:
    tool_oid = _oid(payload.tool_id)
    farmer_oid = _oid(payload.farmer_id)
    farmer = await database.farmers.find_one({"_id": farmer_oid})
    if farmer is None:
        raise HTTPException(status_code=404, detail={"code": "FARMER_NOT_FOUND", "message": "Farmer not found."})
    # Atomic stock decrement prevents renting unavailable stock.
    tool = await database.tools.find_one_and_update(
        {"_id": tool_oid, "is_active": True, "available_quantity": {"$gte": payload.quantity}},
        {"$inc": {"available_quantity": -payload.quantity, "rented_quantity": payload.quantity}, "$set": {"updated_at": datetime.now(timezone.utc)}},
    )
    if tool is None:
        raise HTTPException(status_code=409, detail={"code": "INSUFFICIENT_TOOL_STOCK", "message": "Insufficient available stock for this tool."})
    now = datetime.now(timezone.utc)
    deposit = payload.deposit_collected_paise if payload.deposit_collected_paise is not None else int(tool.get("deposit_paise", 0)) * payload.quantity
    checkout = {
        "tool_id": tool_oid, "tool_name": tool["name"], "tool_code": tool["code"],
        "farmer_id": farmer_oid, "farmer_name": farmer["name"],
        "quantity": payload.quantity, "daily_rate_paise": int(tool.get("daily_rate_paise", 0)),
        "overdue_fee_per_day_paise": int(tool.get("overdue_fee_per_day_paise", 0)),
        "deposit_collected_paise": deposit, "deposit_deduction_paise": 0, "deposit_refund_paise": 0,
        "rental_charge_paise": 0, "overdue_charge_paise": 0,
        "checkout_date": now.date().isoformat(), "expected_return_date": payload.expected_return_date,
        "actual_return_date": None, "status": "out", "notes": payload.notes,
        "checked_out_at": now, "returned_at": None, "checked_out_by": user.id,
    }
    res = await database.tool_checkouts.insert_one(checkout)
    checkout["_id"] = res.inserted_id
    await log_audit(database, "tool.checkout", "tool_checkout", f"Checked out {payload.quantity}x {tool['name']} to {farmer['name']}", str(res.inserted_id), user)
    return _clean(checkout, "tool_id", "farmer_id")


@router.post("/checkouts/{checkout_id}/return")
async def return_tool(payload: ToolReturnCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: StaffUser, checkout_id: str = Path(min_length=1, max_length=50)) -> dict:
    oid = _oid(checkout_id)
    now = datetime.now(timezone.utc)
    actual_str = payload.actual_return_date or now.date().isoformat()
    checkout = await database.tool_checkouts.find_one_and_update(
        {"_id": oid, "status": "out"},
        {"$set": {"status": "returning"}},
    )
    if checkout is None:
        raise HTTPException(status_code=404, detail={"code": "CHECKOUT_NOT_OPEN", "message": "Open tool checkout not found."})
    start_d = date.fromisoformat(checkout["checkout_date"])
    exp_d = date.fromisoformat(checkout["expected_return_date"])
    act_d = date.fromisoformat(actual_str)
    rental_days = max(1, (act_d - start_d).days or 1)
    overdue_days = max(0, (act_d - exp_d).days)
    qty = int(checkout["quantity"])
    rental_charge = rental_days * int(checkout["daily_rate_paise"]) * qty
    overdue_charge = overdue_days * int(checkout.get("overdue_fee_per_day_paise", 0)) * qty
    deposit = int(checkout.get("deposit_collected_paise", 0))
    deduction = min(deposit, payload.damage_deduction_paise + overdue_charge)
    refund = max(0, deposit - deduction)
    await database.tools.update_one(
        {"_id": checkout["tool_id"]},
        {"$inc": {"available_quantity": qty, "rented_quantity": -qty}, "$set": {"updated_at": now}},
    )
    changes = {
        "status": "returned", "actual_return_date": actual_str, "returned_at": now,
        "rental_days": rental_days, "overdue_days": overdue_days,
        "rental_charge_paise": rental_charge, "overdue_charge_paise": overdue_charge,
        "damage_notes": payload.damage_notes, "damage_deduction_paise": payload.damage_deduction_paise,
        "deposit_deduction_paise": deduction, "deposit_refund_paise": refund,
    }
    await database.tool_checkouts.update_one({"_id": oid}, {"$set": changes})
    await log_audit(database, "tool.returned", "tool_checkout", f"Returned {qty}x {checkout['tool_name']}; deposit refund ₹{refund/100:.2f}", checkout_id, user, {"rental_charge_paise": rental_charge, "deposit_refund_paise": refund})
    return _clean(await database.tool_checkouts.find_one({"_id": oid}), "tool_id", "farmer_id")
