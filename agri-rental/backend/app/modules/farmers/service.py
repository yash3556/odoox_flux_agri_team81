from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.billing.service import list_bills
from app.modules.bookings.service import list_booking_requests
from app.modules.farmers.schemas import FarmerCreate
from app.modules.fields.service import list_farmer_fields
from app.modules.jobs.service import list_farmer_jobs
from app.modules.machines.service import list_machines
from app.modules.notifications.service import (
    enqueue_notification,
    list_farmer_notifications,
)
from app.utils.phone import normalize_indian_mobile


async def register_farmer(database: AsyncDatabase, payload: FarmerCreate) -> dict:
    document = payload.model_dump()
    document["created_at"] = datetime.now(timezone.utc)
    document["mobile_verified_at"] = None
    try:
        result = await database.farmers.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MOBILE_ALREADY_REGISTERED", "message": "A farmer with this mobile number already exists."},
        ) from None
    document["_id"] = result.inserted_id
    farmer = serialize_document(document)
    await enqueue_notification(
        database,
        "registration",
        farmer["mobile"],
        farmer["name"],
        "farmer",
        farmer["id"],
    )
    return farmer


async def find_farmer_by_mobile(database: AsyncDatabase, mobile: str) -> dict | None:
    normalized_mobile = normalize_indian_mobile(mobile)
    document = await database.farmers.find_one({"mobile": normalized_mobile})
    return serialize_document(document) if document else None


async def recognize_farmer(database: AsyncDatabase, mobile: str) -> dict | None:
    farmer = await find_farmer_by_mobile(database, mobile)
    if farmer is None:
        return None
    return {
        "farmer": farmer,
        "fields": await list_farmer_fields(database, farmer["id"]),
        "past_requests": await list_booking_requests(
            database, farmer_id=farmer["id"], page_size=100
        ),
    }


async def get_farmer_dashboard(database: AsyncDatabase, farmer_id: str) -> dict:
    try:
        identifier = ObjectId(farmer_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
        ) from None
    farmer_document = await database.farmers.find_one({"_id": identifier})
    if farmer_document is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "FARMER_NOT_FOUND", "message": "Farmer was not found."},
        )
    farmer = serialize_document(farmer_document)
    return {
        "farmer": farmer,
        "fields": await list_farmer_fields(database, farmer_id),
        "bookings": await list_booking_requests(
            database, farmer_id=farmer_id, page_size=100
        ),
        "jobs": await list_farmer_jobs(database, farmer_id),
        "bills": await list_bills(database, farmer_id),
        "notifications": await list_farmer_notifications(
            database, farmer["mobile"], page_size=50
        ),
        "machines": await list_machines(database, is_active=True),
    }
