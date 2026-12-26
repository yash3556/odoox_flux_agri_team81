from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.database import serialize_document
from app.modules.machines.schemas import MachineCreate, MachineUpdate


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"code": "MACHINE_NOT_FOUND", "message": "Machine was not found."},
    )


def _oid(value: str, code: str = "INVALID_MACHINE_ID", msg: str = "Machine ID is invalid.") -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": code, "message": msg}) from None


def _serialize(document: dict) -> dict:
    res = serialize_document(document)
    if res.get("assigned_operator_id") is not None:
        res["assigned_operator_id"] = str(res["assigned_operator_id"])
    res.setdefault("availability_status", "available" if res.get("is_active", True) else "inactive")
    res.setdefault("condition", "good")
    res.setdefault("purchase_cost_paise", 0)
    res.setdefault("current_meter_hours", 0.0)
    res.setdefault("service_interval_hours", 250.0)
    res.setdefault("last_service_hours", 0.0)
    res.setdefault("total_maintenance_cost_paise", 0)
    return res


async def create_machine(database: AsyncDatabase, payload: MachineCreate) -> dict:
    now = datetime.now(timezone.utc)
    document = payload.model_dump()
    if document.get("assigned_operator_id"):
        op_oid = _oid(document["assigned_operator_id"], "INVALID_OPERATOR_ID", "Operator ID is invalid.")
        document["assigned_operator_id"] = op_oid
    if document.get("next_service_due_hours") is None:
        document["next_service_due_hours"] = float(document["last_service_hours"]) + float(document["service_interval_hours"])
    document.update({
        "total_maintenance_cost_paise": 0,
        "is_active": document.get("availability_status") != "inactive",
        "created_at": now,
        "updated_at": now,
    })
    try:
        result = await database.machines.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail={"code": "MACHINE_CODE_EXISTS", "message": "Machine code is already registered."},
        ) from None
    document["_id"] = result.inserted_id
    return _serialize(document)


async def list_machines(
    database: AsyncDatabase,
    machine_type: str | None = None,
    is_active: bool | None = None,
    availability_status: str | None = None,
) -> list[dict]:
    query: dict = {}
    if machine_type is not None:
        query["machine_type"] = machine_type
    if is_active is not None:
        query["is_active"] = is_active
    if availability_status is not None:
        query["availability_status"] = availability_status
    documents = await database.machines.find(query).sort("code", 1).to_list(length=500)
    return [_serialize(document) for document in documents]


async def update_machine(
    database: AsyncDatabase, machine_id: str, payload: MachineUpdate
) -> dict:
    object_id = _oid(machine_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_MACHINE_UPDATE", "message": "Provide at least one machine change."},
        )
    if changes.get("assigned_operator_id"):
        changes["assigned_operator_id"] = _oid(changes["assigned_operator_id"], "INVALID_OPERATOR_ID", "Operator ID is invalid.")
    if changes.get("availability_status") == "inactive":
        changes["is_active"] = False
    elif changes.get("is_active") is False:
        changes.setdefault("availability_status", "inactive")
    elif changes.get("is_active") is True:
        changes.setdefault("availability_status", "available")
    changes["updated_at"] = datetime.now(timezone.utc)
    result = await database.machines.update_one({"_id": object_id}, {"$set": changes})
    if result.matched_count == 0:
        raise _not_found()
    return _serialize(await database.machines.find_one({"_id": object_id}))


async def get_machine_detail(database: AsyncDatabase, machine_id: str) -> dict:
    object_id = _oid(machine_id)
    machine = await database.machines.find_one({"_id": object_id})
    if machine is None:
        raise _not_found()
    jobs = await database.jobs.find({"machine_ids": object_id}).sort("scheduled_starts_at", -1).to_list(length=100)
    fuel = await database.fuel_refills.find({"machine_id": object_id}).sort("refilled_at", -1).to_list(length=100)
    maintenance = await database.maintenance_records.find({"machine_id": object_id}).sort("created_at", -1).to_list(length=100)
    incidents = await database.incidents.find({"machine_id": object_id}).sort("created_at", -1).to_list(length=100)
    bills = await database.bills.find({"machine_ids": object_id}).to_list(length=500)
    fuel_cost = sum(int(f.get("cost_paise", 0)) for f in fuel)
    maint_cost = sum(int(m.get("cost_paise", 0)) for m in maintenance)
    revenue = sum(int(b.get("amount_paise", 0)) for b in bills if b.get("status") != "cancelled")
    def _clean(items: list[dict]) -> list[dict]:
        out = []
        for item in items:
            row = serialize_document(item)
            for k, v in list(row.items()):
                if isinstance(v, ObjectId):
                    row[k] = str(v)
                elif isinstance(v, list):
                    row[k] = [str(x) if isinstance(x, ObjectId) else x for x in v]
            out.append(row)
        return out
    return {
        "machine": _serialize(machine),
        "summary": {
            "total_jobs": len(jobs),
            "completed_jobs": sum(1 for j in jobs if j.get("status") in {"completed", "farmer_confirmed", "billed"}),
            "total_fuel_liters": round(sum(float(f.get("liters", 0)) for f in fuel), 2),
            "total_fuel_cost_paise": fuel_cost,
            "total_maintenance_cost_paise": maint_cost,
            "total_incidents": len(incidents),
            "total_revenue_paise": revenue,
            "net_contribution_paise": revenue - fuel_cost - maint_cost,
        },
        "jobs": _clean(jobs),
        "fuel_records": _clean(fuel),
        "maintenance_records": _clean(maintenance),
        "incidents": _clean(incidents),
    }


async def deactivate_machine(database: AsyncDatabase, machine_id: str) -> dict:
    return await update_machine(
        database,
        machine_id,
        MachineUpdate(is_active=False, availability_status="inactive"),
    )
