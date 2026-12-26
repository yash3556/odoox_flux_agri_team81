from datetime import datetime, timezone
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

router = APIRouter(prefix="/subsidies", tags=["subsidies"])
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]

SubsidyStatus = Literal["draft", "submitted", "under_review", "approved", "rejected", "amount_received"]


class SchemeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=160)
    category: str = Field(default="Machinery", max_length=80)
    department: str = Field(default="Dept. of Agriculture", max_length=160)
    eligibility_criteria: str | None = Field(default=None, max_length=500)
    subsidy_type: Literal["percentage", "fixed"] = "percentage"
    subsidy_percent: float | None = Field(default=None, ge=0, le=100)
    fixed_amount_paise: int | None = Field(default=None, ge=0, le=100_000_000_000)
    max_amount_paise: int | None = Field(default=None, ge=0, le=100_000_000_000)


class ApplicationCreate(BaseModel):
    scheme_id: str
    reference_number: str = Field(min_length=2, max_length=80)
    beneficiary_type: Literal["business", "farmer"] = "business"
    beneficiary_name: str = Field(min_length=1, max_length=160)
    farmer_id: str | None = None
    machine_id: str | None = None
    purchase_cost_paise: int = Field(ge=0, le=100_000_000_000)
    application_date: str | None = None
    notes: str | None = Field(default=None, max_length=500)


class ApplicationUpdate(BaseModel):
    status: SubsidyStatus | None = None
    approved_amount_paise: int | None = Field(default=None, ge=0, le=100_000_000_000)
    received_amount_paise: int | None = Field(default=None, ge=0, le=100_000_000_000)
    approval_date: str | None = None
    payment_date: str | None = None
    rejection_reason: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=500)


def _oid(val: str, msg: str = "Invalid ID.") -> ObjectId:
    try:
        return ObjectId(val)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_ID", "message": msg}) from None


def _clean_app(doc: dict) -> dict:
    res = serialize_document(doc)
    for k in ("scheme_id", "farmer_id", "machine_id"):
        if res.get(k) is not None:
            res[k] = str(res[k])
    approved = int(res.get("approved_amount_paise") or 0)
    received = int(res.get("received_amount_paise") or 0)
    res["approved_amount_paise"] = approved
    res["received_amount_paise"] = received
    res["pending_amount_paise"] = max(0, approved - received)
    return res


@router.get("/schemes")
async def list_schemes(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser) -> list[dict]:
    docs = await database.subsidy_schemes.find({}).sort("name", 1).to_list(length=200)
    return [serialize_document(d) for d in docs]


@router.post("/schemes", status_code=status.HTTP_201_CREATED)
async def create_scheme(payload: SchemeCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser) -> dict:
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "code": payload.code.strip().upper(), "is_active": True, "created_at": now, "updated_at": now}
    try:
        res = await database.subsidy_schemes.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail={"code": "SCHEME_CODE_EXISTS", "message": "Scheme code already exists."}) from None
    doc["_id"] = res.inserted_id
    await log_audit(database, "subsidy_scheme.created", "subsidy_scheme", f"Created scheme {doc['name']}", str(res.inserted_id), user)
    return serialize_document(doc)


@router.get("/applications")
async def list_applications(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    status_filter: SubsidyStatus | None = Query(default=None, alias="status"),
) -> dict:
    query = {"status": status_filter} if status_filter else {}
    docs = await database.subsidy_applications.find(query).sort("created_at", -1).to_list(length=500)
    items = [_clean_app(d) for d in docs]
    return {
        "items": items,
        "summary": {
            "total_applied_paise": sum(int(i.get("claimed_amount_paise", 0)) for i in items),
            "total_approved_paise": sum(int(i.get("approved_amount_paise", 0)) for i in items if i.get("status") in {"approved", "amount_received"}),
            "total_received_paise": sum(int(i.get("received_amount_paise", 0)) for i in items),
            "total_pending_paise": sum(int(i.get("pending_amount_paise", 0)) for i in items if i.get("status") in {"approved", "amount_received"}),
        },
    }


@router.post("/applications", status_code=status.HTTP_201_CREATED)
async def create_application(payload: ApplicationCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser) -> dict:
    scheme_oid = _oid(payload.scheme_id, "Scheme ID is invalid.")
    scheme = await database.subsidy_schemes.find_one({"_id": scheme_oid})
    if scheme is None:
        raise HTTPException(status_code=404, detail={"code": "SCHEME_NOT_FOUND", "message": "Subsidy scheme not found."})
    # Compute eligible claim purely from configured scheme (never hardcoded %).
    if scheme.get("subsidy_type") == "fixed":
        claimed = int(scheme.get("fixed_amount_paise") or 0)
    else:
        pct = float(scheme.get("subsidy_percent") or 0.0)
        claimed = round(payload.purchase_cost_paise * (pct / 100.0))
    if scheme.get("max_amount_paise") is not None:
        claimed = min(claimed, int(scheme["max_amount_paise"]))
    now = datetime.now(timezone.utc)
    doc = {
        "scheme_id": scheme_oid, "scheme_name": scheme["name"], "scheme_code": scheme["code"],
        "subsidy_percent": scheme.get("subsidy_percent"), "subsidy_type": scheme.get("subsidy_type"),
        "reference_number": payload.reference_number.strip(),
        "beneficiary_type": payload.beneficiary_type, "beneficiary_name": payload.beneficiary_name.strip(),
        "farmer_id": _oid(payload.farmer_id) if payload.farmer_id else None,
        "machine_id": _oid(payload.machine_id) if payload.machine_id else None,
        "purchase_cost_paise": payload.purchase_cost_paise,
        "claimed_amount_paise": claimed,
        "approved_amount_paise": 0, "received_amount_paise": 0,
        "status": "draft", "application_date": payload.application_date or now.date().isoformat(),
        "notes": payload.notes, "history": [{"status": "draft", "at": now, "by": user.id}],
        "created_at": now, "updated_at": now,
    }
    res = await database.subsidy_applications.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit(database, "subsidy.created", "subsidy_application", f"Created subsidy application {doc['reference_number']} (₹{claimed/100:.2f})", str(res.inserted_id), user)
    return _clean_app(doc)


@router.patch("/applications/{app_id}")
async def update_application(payload: ApplicationUpdate, database: Annotated[AsyncDatabase, Depends(get_database)], user: AdminUser, app_id: str = Path(min_length=1, max_length=50)) -> dict:
    oid = _oid(app_id, "Application ID is invalid.")
    existing = await database.subsidy_applications.find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=404, detail={"code": "APPLICATION_NOT_FOUND", "message": "Subsidy application not found."})
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE", "message": "Provide at least one change."})
    new_approved = changes.get("approved_amount_paise", int(existing.get("approved_amount_paise", 0)))
    new_received = changes.get("received_amount_paise", int(existing.get("received_amount_paise", 0)))
    if new_received > new_approved and new_approved > 0:
        raise HTTPException(status_code=422, detail={"code": "RECEIVED_EXCEEDS_APPROVED", "message": "Received amount cannot exceed approved amount."})
    if changes.get("status") == "amount_received" and new_received <= 0:
        raise HTTPException(status_code=422, detail={"code": "RECEIVED_AMOUNT_REQUIRED", "message": "Enter the received amount before marking as received."})
    now = datetime.now(timezone.utc)
    changes["updated_at"] = now
    update_doc: dict = {"$set": changes}
    if "status" in changes:
        update_doc["$push"] = {"history": {"status": changes["status"], "at": now, "by": user.id}}
    await database.subsidy_applications.update_one({"_id": oid}, update_doc)
    await log_audit(database, "subsidy.updated", "subsidy_application", f"Updated subsidy application {existing['reference_number']} ({changes.get('status', existing['status'])})", app_id, user, {k: str(v) for k, v in changes.items() if k != "updated_at"})
    return _clean_app(await database.subsidy_applications.find_one({"_id": oid}))
