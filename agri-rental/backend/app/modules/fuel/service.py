from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.fuel.schemas import FuelRefillCreate


def _object_id(value: str, code: str, message: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": code, "message": message}) from None


def _refill_view(document: dict) -> dict:
    result = serialize_document(document)
    result["machine_id"] = str(result["machine_id"])
    if result.get("job_id") is not None:
        result["job_id"] = str(result["job_id"])
    result["recorded_by"] = str(result["recorded_by"])
    return result


async def create_fuel_refill(
    database: AsyncDatabase,
    payload: FuelRefillCreate,
    recorded_by: str,
) -> dict:
    machine_id = _object_id(
        payload.machine_id, "INVALID_MACHINE_ID", "Machine ID is invalid."
    )
    actor_id = _object_id(
        recorded_by, "INVALID_STAFF_ID", "Staff ID is invalid."
    )
    machine = await database.machines.find_one({"_id": machine_id})
    if machine is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "MACHINE_NOT_FOUND", "message": "Machine was not found."},
        )
    job_id = None
    if payload.job_id is not None:
        job_id = _object_id(payload.job_id, "INVALID_JOB_ID", "Job ID is invalid.")
        job = await database.jobs.find_one({"_id": job_id})
        if job is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "JOB_NOT_FOUND", "message": "Job was not found."},
            )
        if machine_id not in job.get("machine_ids", []):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "FUEL_JOB_MACHINE_MISMATCH",
                    "message": "The refill machine is not assigned to this job.",
                },
            )
    now = datetime.now(timezone.utc)
    document = {
        "machine_id": machine_id,
        "job_id": job_id,
        "liters": payload.liters,
        "cost_paise": payload.cost_paise,
        "hour_meter": payload.hour_meter,
        "refilled_at": (
            payload.refilled_at.astimezone(timezone.utc)
            if payload.refilled_at is not None
            else now
        ),
        "source_note": payload.source_note,
        "recorded_by": actor_id,
        "created_at": now,
    }
    result = await database.fuel_refills.insert_one(document)
    document["_id"] = result.inserted_id
    return _refill_view(document)


async def list_fuel_refills(
    database: AsyncDatabase,
    machine_id: str | None = None,
    job_id: str | None = None,
) -> list[dict]:
    query: dict = {}
    if machine_id is not None:
        query["machine_id"] = _object_id(
            machine_id, "INVALID_MACHINE_ID", "Machine ID is invalid."
        )
    if job_id is not None:
        query["job_id"] = _object_id(job_id, "INVALID_JOB_ID", "Job ID is invalid.")
    documents = await database.fuel_refills.find(query).sort(
        "refilled_at", -1
    ).to_list(length=500)
    return [_refill_view(document) for document in documents]
