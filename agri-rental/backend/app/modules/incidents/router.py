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
from app.modules.scheduling.reservation_state import get_schedule_state

router = APIRouter(prefix="/incidents", tags=["incidents"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
FieldUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "operator"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner", "operator"))]


class IncidentCreate(BaseModel):
    machine_id: str
    job_id: str | None = None
    incident_type: Literal["breakdown", "stuck_in_field", "accident", "hydraulic_leak", "electrical", "other"] = "breakdown"
    severity: Literal["low", "medium", "high", "critical"] = "high"
    location: str | None = Field(default=None, max_length=200)
    description: str = Field(min_length=3, max_length=1_000)


class IncidentUpdate(BaseModel):
    status: Literal["open", "in_recovery", "resolved", "closed"] | None = None
    recovery_notes: str | None = Field(default=None, max_length=1_000)
    recovery_cost_paise: int | None = Field(default=None, ge=0, le=100_000_000)
    downtime_hours: float | None = Field(default=None, ge=0, le=5_000)
    replacement_machine_id: str | None = None
    mark_machine_available: bool = False


def _oid(v: str) -> ObjectId:
    try:
        return ObjectId(v)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_ID", "message": "Invalid ID."}) from None


def _clean(doc: dict) -> dict:
    r = serialize_document(doc)
    for k in ("machine_id", "job_id", "replacement_machine_id"):
        if r.get(k) is not None:
            r[k] = str(r[k])
    return r


@router.get("")
async def list_incidents(database: Annotated[AsyncDatabase, Depends(get_database)], user: ReadUser, status_filter: str | None = Query(default=None, alias="status")) -> list[dict]:
    query: dict = {}
    if status_filter:
        query["status"] = status_filter
    if user.role == "operator":
        query["reported_by"] = user.id
    docs = await database.incidents.find(query).sort("created_at", -1).to_list(length=500)
    return [_clean(d) for d in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_incident(payload: IncidentCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: FieldUser) -> dict:
    m_oid = _oid(payload.machine_id)
    machine = await database.machines.find_one({"_id": m_oid})
    if machine is None:
        raise HTTPException(status_code=404, detail={"code": "MACHINE_NOT_FOUND", "message": "Machine not found."})
    now = datetime.now(timezone.utc)
    # Find affected scheduled reservations so admin can reschedule cleanly.
    state = await get_schedule_state(database)
    affected = [
        str(r["_id"]) for r in state["reservations"]
        if r.get("status") == "scheduled" and m_oid in r.get("machine_ids", []) and r["ends_at"] >= now
    ]
    doc = {
        **payload.model_dump(), "machine_id": m_oid, "machine_code": machine["code"],
        "machine_name": machine["name"], "job_id": _oid(payload.job_id) if payload.job_id else None,
        "status": "open", "affected_reservation_ids": affected,
        "recovery_cost_paise": 0, "downtime_hours": 0.0,
        "replacement_machine_id": None, "recovery_notes": None,
        "reported_by": user.id, "reported_by_name": user.name,
        "created_at": now, "updated_at": now, "resolved_at": None,
    }
    res = await database.incidents.insert_one(doc)
    doc["_id"] = res.inserted_id
    # Quarantine machine from new bookings immediately.
    await database.machines.update_one({"_id": m_oid}, {"$set": {"availability_status": "breakdown", "updated_at": now}})
    await log_audit(database, "incident.reported", "incident", f"Reported {payload.incident_type} on {machine['code']} ({len(affected)} affected reservations)", str(res.inserted_id), user)
    return _clean(doc)


@router.patch("/{incident_id}")
async def update_incident(payload: IncidentUpdate, database: Annotated[AsyncDatabase, Depends(get_database)], user: StaffUser, incident_id: str = Path(min_length=1, max_length=50)) -> dict:
    oid = _oid(incident_id)
    existing = await database.incidents.find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=404, detail={"code": "INCIDENT_NOT_FOUND", "message": "Incident not found."})
    changes = payload.model_dump(exclude_unset=True)
    mark_avail = changes.pop("mark_machine_available", False)
    if changes.get("replacement_machine_id"):
        changes["replacement_machine_id"] = _oid(changes["replacement_machine_id"])
    now = datetime.now(timezone.utc)
    changes["updated_at"] = now
    if changes.get("status") in {"resolved", "closed"} and not existing.get("resolved_at"):
        changes["resolved_at"] = now
    await database.incidents.update_one({"_id": oid}, {"$set": changes})
    if mark_avail or changes.get("status") == "closed":
        await database.machines.update_one({"_id": existing["machine_id"]}, {"$set": {"availability_status": "available", "updated_at": now}})
    await log_audit(database, "incident.updated", "incident", f"Updated incident {incident_id} ({changes.get('status', existing['status'])})", incident_id, user)
    return _clean(await database.incidents.find_one({"_id": oid}))
