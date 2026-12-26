from datetime import datetime, timezone

from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.farmers.schemas import FarmerCreate
from app.modules.fields.service import list_farmer_fields
from app.modules.bookings.service import list_booking_requests
from app.modules.notifications.service import enqueue_notification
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
