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

router = APIRouter(prefix="/maintenance", tags=["maintenance"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner", "operator"))]


class MaintenanceCreate(BaseModel):
    machine_id: str
    work_type: Literal["scheduled_service", "repair", "inspection", "parts_replacement"] = "scheduled_service"
    description: str = Field(min_length=2, max_length=500)
    mechanic_name: str | None = Field(default=None, max_length=120)
    spare_parts: str | None = Field(default=None, max_length=400)
    cost_paise: int = Field(default=0, ge=0, le=100_000_000)
    meter_hours_at_service: float | None = Field(default=None, ge=0)
    service_date: str | None = None
    status: Literal["scheduled", "in_progress", "completed"] = "scheduled"


class MaintenanceUpdate(BaseModel):
    status: Literal["scheduled", "in_progress", "completed"] | None = None
    mechanic_name: str | None = Field(default=None, max_length=120)
    spare_parts: str | None = Field(default=None, max_length=400)
    cost_paise: int | None = Field(default=None, ge=0, le=100_000_000)
    meter_hours_at_service: float | None = Field(default=None, ge=0)
    description: str | None = Field(default=None, max_length=500)


def _oid(v: str) -> ObjectId:
    try:
        return ObjectId(v)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_ID", "message": "Invalid ID."}) from None


def _clean(doc: dict) -> dict:
    r = serialize_document(doc)
    if r.get("machine_id") is not None:
        r["machine_id"] = str(r["machine_id"])
    return r


@router.get("/alerts")
async def maintenance_alerts(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser) -> list[dict]:
    machines = await database.machines.find({"is_active": True}).to_list(length=500)
    alerts = []
    for m in machines:
        cur = float(m.get("current_meter_hours", 0))
        due = m.get("next_service_due_hours")
        status_val = m.get("availability_status", "available")
        if status_val in {"maintenance", "breakdown"} or (due is not None and cur >= float(due) - 25):
            alerts.append({
                "machine_id": str(m["_id"]), "code": m["code"], "name": m["name"],
                "availability_status": status_val, "current_meter_hours": cur,
                "next_service_due_hours": float(due) if due is not None else None,
                "severity": "critical" if status_val == "breakdown" or (due is not None and cur >= float(due)) else "warning",
            })
    return alerts


@router.get("")
async def list_maintenance(database: Annotated[AsyncDatabase, Depends(get_database)], _: ReadUser, machine_id: str | None = Query(default=None)) -> list[dict]:
    query = {"machine_id": _oid(machine_id)} if machine_id else {}
    docs = await database.maintenance_records.find(query).sort("created_at", -1).to_list(length=500)
    return [_clean(d) for d in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_maintenance(payload: MaintenanceCreate, database: Annotated[AsyncDatabase, Depends(get_database)], user: StaffUser) -> dict:
    m_oid = _oid(payload.machine_id)
    machine = await database.machines.find_one({"_id": m_oid})
    if machine is None:
        raise HTTPException(status_code=404, detail={"code": "MACHINE_NOT_FOUND", "message": "Machine not found."})
    now = datetime.now(timezone.utc)
    doc = {
        **payload.model_dump(), "machine_id": m_oid, "machine_code": machine["code"],
        "machine_name": machine["name"], "service_date": payload.service_date or now.date().isoformat(),
        "created_by": user.id, "created_at": now, "updated_at": now,
    }
    res = await database.maintenance_records.insert_one(doc)
    doc["_id"] = res.inserted_id
    # Update machine status & service schedule cleanly.
    m_update: dict = {"updated_at": now}
    if payload.status == "completed":
        svc_hrs = payload.meter_hours_at_service if payload.meter_hours_at_service is not None else float(machine.get("current_meter_hours", 0))
        interval = float(machine.get("service_interval_hours", 250))
        m_update.update({"last_service_date": doc["service_date"], "last_service_hours": svc_hrs, "next_service_due_hours": svc_hrs + interval, "availability_status": "available"})
        await database.machines.update_one({"_id": m_oid}, {"$set": m_update, "$inc": {"total_maintenance_cost_paise": payload.cost_paise}})
    elif payload.status == "in_progress":
        m_update["availability_status"] = "maintenance"
        await database.machines.update_one({"_id": m_oid}, {"$set": m_update})
    await log_audit(database, "maintenance.created", "maintenance", f"{payload.work_type} on {machine['code']} (₹{payload.cost_paise/100:.2f})", str(res.inserted_id), user)
    return _clean(doc)


@router.patch("/{record_id}")
async def update_maintenance(payload: MaintenanceUpdate, database: Annotated[AsyncDatabase, Depends(get_database)], user: StaffUser, record_id: str = Path(min_length=1, max_length=50)) -> dict:
    oid = _oid(record_id)
    rec = await database.maintenance_records.find_one({"_id": oid})
    if rec is None:
        raise HTTPException(status_code=404, detail={"code": "RECORD_NOT_FOUND", "message": "Maintenance record not found."})
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    now = datetime.now(timezone.utc)
    changes["updated_at"] = now
    await database.maintenance_records.update_one({"_id": oid}, {"$set": changes})
    cost_delta = int(changes.get("cost_paise", rec.get("cost_paise", 0))) - int(rec.get("cost_paise", 0))
    if changes.get("status") == "completed" and rec.get("status") != "completed":
        machine = await database.machines.find_one({"_id": rec["machine_id"]})
        if machine:
            svc_hrs = changes.get("meter_hours_at_service", rec.get("meter_hours_at_service", float(machine.get("current_meter_hours", 0))))
            interval = float(machine.get("service_interval_hours", 250))
            await database.machines.update_one(
                {"_id": rec["machine_id"]},
                {"$set": {"last_service_date": now.date().isoformat(), "last_service_hours": svc_hrs, "next_service_due_hours": svc_hrs + interval, "availability_status": "available", "updated_at": now},
                 "$inc": {"total_maintenance_cost_paise": int(changes.get("cost_paise", rec.get("cost_paise", 0)))}},
            )
    elif cost_delta != 0 and rec.get("status") == "completed":
        await database.machines.update_one({"_id": rec["machine_id"]}, {"$inc": {"total_maintenance_cost_paise": cost_delta}})
    await log_audit(database, "maintenance.updated", "maintenance", f"Updated maintenance {record_id}", record_id, user)
    return _clean(await database.maintenance_records.find_one({"_id": oid}))
