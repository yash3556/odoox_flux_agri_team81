from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document


def _bill_view(document: dict) -> dict:
    result = serialize_document(document)
    for key in (
        "job_id",
        "reservation_id",
        "booking_request_id",
        "farmer_id",
        "operator_id",
    ):
        result[key] = str(result[key])
    result["machine_ids"] = [str(value) for value in result["machine_ids"]]
    return result


def _bill_amount(job: dict) -> tuple[int, float | None, float | None]:
    rate = job.get("agreed_rate_paise")
    basis = job.get("agreed_rate_basis")
    if rate is None or basis is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "JOB_RATE_NOT_CONFIGURED",
                "message": "The job does not have a configured billing rate.",
            },
        )
    meter_hours = None
    area_acres = None
    if basis == "per_hour":
        start_meter = job.get("start_hour_meter")
        end_meter = job.get("end_hour_meter")
        if start_meter is None or end_meter is None:
            raise HTTPException(
                status_code=409,
                detail={"code": "JOB_HOUR_METERS_MISSING", "message": "Hour meter readings are required."},
            )
        meter_hours = end_meter - start_meter
        amount = round(rate * meter_hours)
    elif basis == "per_acre":
        area_acres = job.get("actual_area_acres")
        if area_acres is None:
            raise HTTPException(
                status_code=409,
                detail={"code": "JOB_AREA_MISSING", "message": "Actual area is required."},
            )
        amount = round(rate * area_acres)
    elif basis in {"per_day", "per_job"}:
        amount = rate
    else:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_RATE_BASIS_INVALID", "message": "The billing basis is not supported."},
        )
    return amount, meter_hours, area_acres


async def generate_bill(database: AsyncDatabase, job: dict) -> dict:
    existing = await database.bills.find_one({"job_id": job["_id"]})
    if existing is not None:
        return existing
    amount, meter_hours, area_acres = _bill_amount(job)
    document = {
        "job_id": job["_id"],
        "reservation_id": job["reservation_id"],
        "booking_request_id": job["booking_request_id"],
        "farmer_id": job["farmer_id"],
        "rental_type": job["rental_type"],
        "machine_ids": job["machine_ids"],
        "operator_id": job["operator_id"],
        "rate_paise": job["agreed_rate_paise"],
        "rate_basis": job["agreed_rate_basis"],
        "meter_hours": meter_hours,
        "actual_area_acres": area_acres,
        "amount_paise": amount,
        "status": "due",
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = await database.bills.insert_one(document)
    except DuplicateKeyError:
        existing = await database.bills.find_one({"job_id": job["_id"]})
        if existing is None:
            raise
        return existing
    document["_id"] = result.inserted_id
    return document


async def list_bills(
    database: AsyncDatabase, farmer_id: str | None = None
) -> list[dict]:
    query: dict = {}
    if farmer_id is not None:
        try:
            query["farmer_id"] = ObjectId(farmer_id)
        except InvalidId:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
            ) from None
    documents = await database.bills.find(query).sort("created_at", -1).to_list(
        length=500
    )
    return [_bill_view(document) for document in documents]


async def get_bill(database: AsyncDatabase, bill_id: str) -> dict:
    try:
        identifier = ObjectId(bill_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_BILL_ID", "message": "Bill ID is invalid."},
        ) from None
    document = await database.bills.find_one({"_id": identifier})
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "BILL_NOT_FOUND", "message": "Bill was not found."},
        )
    return _bill_view(document)
