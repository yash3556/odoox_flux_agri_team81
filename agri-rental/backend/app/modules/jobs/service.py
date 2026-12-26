from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, UploadFile
from pymongo.errors import DuplicateKeyError, PyMongoError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.database import serialize_document
from app.modules.billing.service import generate_bill
from app.modules.jobs.schemas import (
    FarmerConfirmationCreate,
    JobCreate,
    JobReadings,
    JobStart,
)
from app.modules.scheduling.reservation_state import get_schedule_state

MAX_PHOTO_BYTES = 5 * 1024 * 1024
LOCAL_ZONE = ZoneInfo("Asia/Kolkata")


def _object_id(value: str, code: str, message: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": code, "message": message}) from None


def _job_view(document: dict) -> dict:
    result = serialize_document(document)
    for key in (
        "reservation_id",
        "booking_request_id",
        "farmer_id",
        "field_id",
        "operator_id",
        "bill_id",
    ):
        if result.get(key) is not None:
            result[key] = str(result[key])
    result["machine_ids"] = [str(value) for value in result.get("machine_ids", [])]
    result.pop("completion_photo_storage_key", None)
    return result


async def _require_job(database: AsyncDatabase, job_id: str) -> dict:
    identifier = _object_id(job_id, "INVALID_JOB_ID", "Job ID is invalid.")
    document = await database.jobs.find_one({"_id": identifier})
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "JOB_NOT_FOUND", "message": "Job was not found."},
        )
    return document


async def _reservation_for_job(
    database: AsyncDatabase, reservation_id: ObjectId
) -> dict:
    state = await get_schedule_state(database)
    reservation = next(
        (
            item
            for item in state["reservations"]
            if item["_id"] == reservation_id and item.get("status") == "scheduled"
        ),
        None,
    )
    if reservation is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "SCHEDULED_RESERVATION_NOT_FOUND",
                "message": "A scheduled reservation was not found.",
            },
        )
    return reservation


async def create_job(database: AsyncDatabase, payload: JobCreate) -> dict:
    reservation_id = _object_id(
        payload.reservation_id,
        "INVALID_RESERVATION_ID",
        "Reservation ID is invalid.",
    )
    existing = await database.jobs.find_one({"reservation_id": reservation_id})
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "JOB_ALREADY_EXISTS",
                "message": "A job already exists for this reservation.",
            },
        )

    reservation = await _reservation_for_job(database, reservation_id)
    request = await database.booking_requests.find_one(
        {"_id": reservation["booking_request_id"]}
    )
    if request is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "BOOKING_REQUEST_NOT_FOUND", "message": "Booking request was not found."},
        )
    farmer_id = request.get("farmer_id")
    if farmer_id is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "JOB_FARMER_NOT_LINKED",
                "message": "The booking request must be linked to a farmer before a job is created.",
            },
        )
    farmer = await database.farmers.find_one({"_id": farmer_id}, {"_id": 1})
    if farmer is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "FARMER_NOT_FOUND", "message": "Farmer was not found."},
        )

    now = datetime.now(timezone.utc)
    document = {
        "reservation_id": reservation_id,
        "booking_request_id": reservation["booking_request_id"],
        "farmer_id": farmer_id,
        "field_id": request.get("field_id"),
        "operator_id": reservation["operator_id"],
        "machine_ids": reservation["machine_ids"],
        "rental_type": reservation["rental_type"],
        "village": reservation["village"],
        "status": "scheduled",
        "start_hour_meter": None,
        "end_hour_meter": None,
        "actual_area_acres": None,
        "completion_photo": None,
        "completion_photo_storage_key": None,
        "farmer_confirmation": None,
        "bill_id": None,
        "agreed_rate_paise": reservation["agreed_rate_paise"],
        "agreed_rate_basis": reservation["agreed_rate_basis"],
        "rate_source": reservation["rate_source"],
        "scheduled_starts_at": reservation["starts_at"],
        "scheduled_ends_at": reservation["ends_at"],
        "started_at": None,
        "completed_at": None,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await database.jobs.insert_one(document)
    except DuplicateKeyError:
        existing = await database.jobs.find_one({"reservation_id": reservation_id})
        if existing is None:
            raise
        return _job_view(existing)
    document["_id"] = result.inserted_id
    return _job_view(document)


async def start_job(database: AsyncDatabase, job_id: str, payload: JobStart) -> dict:
    document = await _require_job(database, job_id)
    if document["status"] not in {"scheduled", "assigned", "accepted"}:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_NOT_STARTABLE", "message": "Only scheduled, assigned, or accepted jobs can be started."},
        )
    now = datetime.now(timezone.utc)
    result = await database.jobs.update_one(
        {"_id": document["_id"], "status": document["status"]},
        {
            "$set": {
                "status": "in_progress",
                "start_hour_meter": payload.start_hour_meter,
                "started_at": now,
                "updated_at": now,
            }
        },
    )
    if result.matched_count != 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_STATE_CHANGED", "message": "The job state changed before it could be started."},
        )
    document.update(
        {
            "status": "in_progress",
            "start_hour_meter": payload.start_hour_meter,
            "started_at": now,
            "updated_at": now,
        }
    )
    return _job_view(document)


async def record_job_readings(
    database: AsyncDatabase, job_id: str, payload: JobReadings
) -> dict:
    document = await _require_job(database, job_id)
    if document["status"] != "in_progress":
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_READINGS_NOT_ALLOWED", "message": "Readings can only be recorded during an active job."},
        )
    start_meter = document.get("start_hour_meter")
    if start_meter is None or payload.end_hour_meter < start_meter:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_HOUR_METER_RANGE",
                "message": "End hour meter must be greater than or equal to the start hour meter.",
            },
        )
    now = datetime.now(timezone.utc)
    result = await database.jobs.update_one(
        {"_id": document["_id"], "status": "in_progress"},
        {
            "$set": {
                "end_hour_meter": payload.end_hour_meter,
                "actual_area_acres": payload.actual_area_acres,
                "updated_at": now,
            }
        },
    )
    if result.matched_count != 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_STATE_CHANGED", "message": "The job state changed before readings could be saved."},
        )
    document.update(
        {
            "end_hour_meter": payload.end_hour_meter,
            "actual_area_acres": payload.actual_area_acres,
            "updated_at": now,
        }
    )
    return _job_view(document)


def _detect_photo(data: bytes) -> tuple[str, str] | None:
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return "image/jpeg", ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND\xaeB`\x82" in data[-16:]:
        return "image/png", ".png"
    return None


async def upload_completion_photo(
    database: AsyncDatabase, job_id: str, upload: UploadFile
) -> dict:
    document = await _require_job(database, job_id)
    if document["status"] != "in_progress":
        raise HTTPException(
            status_code=409,
            detail={"code": "PHOTO_NOT_ALLOWED", "message": "A completion photo can only be added to an active job."},
        )
    content = await upload.read(MAX_PHOTO_BYTES + 1)
    if not content:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_PHOTO", "message": "The photo is empty."})
    if len(content) > MAX_PHOTO_BYTES:
        raise HTTPException(
            status_code=413,
            detail={"code": "PHOTO_TOO_LARGE", "message": "Photos must not exceed 5 MB."},
        )
    detected = _detect_photo(content)
    if detected is None:
        raise HTTPException(
            status_code=415,
            detail={"code": "UNSUPPORTED_PHOTO_CONTENT", "message": "Only valid JPG and PNG photos are accepted."},
        )
    media_type, extension = detected
    storage_key = f"{uuid4().hex}{extension}"
    directory = Path(get_settings().upload_directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    file_path = directory / storage_key
    file_created = False
    try:
        with file_path.open("xb") as stored_file:
            file_created = True
            stored_file.write(content)
    except OSError:
        if file_created:
            file_path.unlink(missing_ok=True)
        raise
    now = datetime.now(timezone.utc)
    photo = {
        "media_type": media_type,
        "size_bytes": len(content),
        "uploaded_at": now,
    }
    try:
        result = await database.jobs.update_one(
            {"_id": document["_id"], "status": "in_progress"},
            {
                "$set": {
                    "completion_photo": photo,
                    "completion_photo_storage_key": storage_key,
                    "updated_at": now,
                }
            },
        )
    except PyMongoError:
        file_path.unlink(missing_ok=True)
        raise
    if result.matched_count != 1:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_STATE_CHANGED", "message": "The job state changed before the photo could be saved."},
        )
    document.update(
        {
            "completion_photo": photo,
            "completion_photo_storage_key": storage_key,
            "updated_at": now,
        }
    )
    return _job_view(document)


async def confirm_farmer(
    database: AsyncDatabase,
    job_id: str,
    payload: FarmerConfirmationCreate,
) -> dict:
    document = await _require_job(database, job_id)
    if document["status"] != "in_progress":
        raise HTTPException(
            status_code=409,
            detail={"code": "FARMER_CONFIRMATION_NOT_ALLOWED", "message": "Farmer confirmation can only be recorded for an active job."},
        )
    if (
        document.get("start_hour_meter") is None
        or document.get("end_hour_meter") is None
        or document.get("actual_area_acres") is None
        or document.get("completion_photo") is None
    ):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "JOB_INCOMPLETE",
                "message": "Hour meter readings, actual area, and a completion photo are required before farmer confirmation.",
            },
        )
    now = datetime.now(timezone.utc)
    confirmation = {
        "confirmed": payload.confirmed,
        "confirmed_by": payload.confirmed_by,
        "remarks": payload.remarks,
        "confirmed_at": now,
    }
    status = "awaiting_confirmation" if payload.confirmed else "confirmation_rejected"
    result = await database.jobs.update_one(
        {"_id": document["_id"], "status": "in_progress"},
        {
            "$set": {
                "farmer_confirmation": confirmation,
                "status": status,
                "updated_at": now,
            }
        },
    )
    if result.matched_count != 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_STATE_CHANGED", "message": "The job state changed before confirmation could be saved."},
        )
    document.update(
        {"farmer_confirmation": confirmation, "status": status, "updated_at": now}
    )
    return _job_view(document)


async def complete_job(database: AsyncDatabase, job_id: str) -> dict:
    document = await _require_job(database, job_id)
    if document["status"] == "completed":
        return _job_view(document)
    if document["status"] != "awaiting_confirmation":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "JOB_NOT_READY_FOR_COMPLETION",
                "message": "The farmer must confirm the completed job before billing.",
            },
        )
    bill = await generate_bill(database, document)
    now = datetime.now(timezone.utc)
    result = await database.jobs.update_one(
        {"_id": document["_id"], "status": "awaiting_confirmation"},
        {
            "$set": {
                "status": "completed",
                "bill_id": bill["_id"],
                "completed_at": now,
                "updated_at": now,
            }
        },
    )
    if result.matched_count != 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_STATE_CHANGED", "message": "The job state changed before completion could be saved."},
        )
    document.update(
        {
            "status": "completed",
            "bill_id": bill["_id"],
            "completed_at": now,
            "updated_at": now,
        }
    )
    return _job_view(document)


async def get_job(database: AsyncDatabase, job_id: str) -> dict:
    return _job_view(await _require_job(database, job_id))


async def list_jobs(
    database: AsyncDatabase,
    status: str | None = None,
    day: date | None = None,
) -> list[dict]:
    query = {} if status is None else {"status": status}
    documents = await database.jobs.find(query).sort("scheduled_starts_at", 1).to_list(
        length=500
    )
    if day is not None:
        documents = [
            document
            for document in documents
            if document["scheduled_starts_at"].astimezone(LOCAL_ZONE).date() == day
        ]
    return [_job_view(document) for document in documents]


async def list_farmer_jobs(database: AsyncDatabase, farmer_id: str) -> list[dict]:
    try:
        identifier = ObjectId(farmer_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
        ) from None
    documents = await database.jobs.find({"farmer_id": identifier}).sort(
        "scheduled_starts_at", -1
    ).to_list(length=500)
    return [_job_view(document) for document in documents]


async def list_operator_jobs(
    database: AsyncDatabase, operator_id: str, day: date | None = None
) -> list[dict]:
    identifier = _object_id(
        operator_id, "INVALID_OPERATOR_ID", "Operator ID is invalid."
    )
    documents = await database.jobs.find({"operator_id": identifier}).sort(
        "scheduled_starts_at", 1
    ).to_list(length=500)
    if day is not None:
        documents = [
            document
            for document in documents
            if document["scheduled_starts_at"].astimezone(LOCAL_ZONE).date() == day
        ]
    return [_job_view(document) for document in documents]


async def get_completion_photo(database: AsyncDatabase, job_id: str) -> tuple[Path, str]:
    document = await _require_job(database, job_id)
    photo = document.get("completion_photo")
    storage_key = document.get("completion_photo_storage_key")
    if photo is None or storage_key is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "COMPLETION_PHOTO_NOT_FOUND", "message": "A completion photo is not available."},
        )
    if Path(storage_key).name != storage_key:
        raise RuntimeError("Stored completion photo key is invalid")
    file_path = Path(get_settings().upload_directory).resolve() / storage_key
    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail={"code": "COMPLETION_PHOTO_FILE_NOT_FOUND", "message": "Stored completion photo is unavailable."},
        )
    return file_path, photo["media_type"]
