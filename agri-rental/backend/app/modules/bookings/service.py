from datetime import date, datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.bookings.schemas import BookingRequestCreate, BookingRequestUpdate
from app.modules.notifications.service import enqueue_notification


def _request_view(document: dict) -> dict:
    result = serialize_document(document)
    result.setdefault("group_booking_id", None)
    for key in ("farmer_id", "field_id", "group_booking_id"):
        if result.get(key) is not None:
            result[key] = str(result[key])
    if result.get("source") == "sarpanch_group":
        result["group_booking_id"] = result["id"]
    return result


def _missing_information(document: dict) -> list[str]:
    missing: list[str] = []
    if not document.get("farmer_id") and not document.get("contact_mobile"):
        missing.append("farmer_or_contact_mobile")
    if not document.get("village"):
        missing.append("village")
    if not document.get("rental_type"):
        missing.append("rental_type")
    if not document.get("requested_date"):
        missing.append("requested_date")
    return missing


async def _link_farmer_and_field(database: AsyncDatabase, document: dict) -> None:
    has_rate = document.get("agreed_rate_paise") is not None
    has_basis = document.get("agreed_rate_basis") is not None
    if has_rate != has_basis:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INCOMPLETE_GROUP_RATE",
                "message": "Agreed group rate amount and basis must be provided together.",
            },
        )
    if has_rate and document.get("source") != "sarpanch_group":
        raise HTTPException(
            status_code=422,
            detail={
                "code": "GROUP_RATE_REQUIRES_PARENT",
                "message": "Agreed group rates can only be set on the sarpanch group request.",
            },
        )
    farmer_id = document.get("farmer_id")
    contact_mobile = document.get("contact_mobile")
    farmer_oid = None
    if farmer_id:
        try:
            farmer_oid = ObjectId(farmer_id)
        except InvalidId:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
            ) from None
        farmer = await database.farmers.find_one({"_id": farmer_oid})
        if farmer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "FARMER_NOT_FOUND", "message": "Farmer was not found."},
            )
        if contact_mobile and contact_mobile != farmer.get("mobile"):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "FARMER_MOBILE_MISMATCH",
                    "message": "The contact mobile does not match the selected farmer.",
                },
            )
    elif contact_mobile:
        farmer = await database.farmers.find_one({"mobile": contact_mobile})
        if farmer is not None:
            farmer_oid = farmer["_id"]
            document["farmer_id"] = farmer_oid
    else:
        farmer = None
        farmer_oid = None

    if farmer is not None:
        for key in ("contact_name", "contact_mobile", "village", "district"):
            if document.get(key) is None:
                document[key] = farmer.get(
                    {"contact_name": "name", "contact_mobile": "mobile"}.get(key, key)
                )
    if document.get("field_id"):
        try:
            field_oid = ObjectId(document["field_id"])
        except InvalidId:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_FIELD_ID", "message": "Field ID is invalid."},
            ) from None
        field = await database.fields.find_one({"_id": field_oid})
        if field is None or farmer_oid is None or field["farmer_id"] != farmer_oid:
            raise HTTPException(
                status_code=422,
                detail={"code": "FIELD_FARMER_MISMATCH", "message": "The field does not belong to this farmer."},
            )
        if document.get("crop") is None:
            document["crop"] = field["crop"]
    group_booking_id = document.get("group_booking_id")
    if group_booking_id:
        if document.get("source") == "sarpanch_group":
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_GROUP_PARENT",
                    "message": "A sarpanch group request cannot be nested under another group.",
                },
            )
        try:
            group_oid = ObjectId(group_booking_id)
        except InvalidId:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_GROUP_BOOKING_ID", "message": "Group booking ID is invalid."},
            ) from None
        group = await database.booking_requests.find_one(
            {"_id": group_oid, "source": "sarpanch_group"}
        )
        if group is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "GROUP_BOOKING_NOT_FOUND",
                    "message": "The sarpanch group request was not found.",
                },
            )
        document["group_booking_id"] = group_oid


def _to_storage(document: dict) -> dict:
    result = dict(document)
    requested_date = result.get("requested_date")
    if isinstance(requested_date, date) and not isinstance(requested_date, datetime):
        result["requested_date"] = requested_date.isoformat()
    for key in ("farmer_id", "field_id", "group_booking_id"):
        if result.get(key):
            if not isinstance(result[key], ObjectId):
                try:
                    result[key] = ObjectId(result[key])
                except InvalidId:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail={
                            "code": f"INVALID_{key.upper()}",
                            "message": f"{key.replace('_', ' ').title()} is invalid.",
                        },
                    ) from None
    return result


async def create_booking_request(
    database: AsyncDatabase, payload: BookingRequestCreate
) -> dict:
    document = payload.model_dump()
    await _link_farmer_and_field(database, document)
    now = datetime.now(timezone.utc)
    missing = _missing_information(document)
    document.update(
        {
            "status": "needs_information" if missing else "received",
            "missing_information": missing,
            "created_at": now,
            "updated_at": now,
        }
    )
    stored = _to_storage(document)
    result = await database.booking_requests.insert_one(stored)
    stored["_id"] = result.inserted_id
    response = _request_view(stored)
    notification_type = "missed_call" if response["source"] == "missed_call" else "request_received"
    await enqueue_notification(
        database,
        notification_type,
        response.get("contact_mobile"),
        response.get("contact_name"),
        "booking_request",
        response["id"],
        response.get("rental_type"),
        response.get("requested_date"),
    )
    return response


async def update_booking_request(
    database: AsyncDatabase, request_id: str, payload: BookingRequestUpdate
) -> dict:
    try:
        object_id = ObjectId(request_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_REQUEST_ID", "message": "Booking request ID is invalid."},
        ) from None
    existing = await database.booking_requests.find_one({"_id": object_id})
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "REQUEST_NOT_FOUND", "message": "Booking request was not found."},
        )
    updated = {key: value for key, value in payload.model_dump(exclude_unset=True).items()}
    merged = {**existing, **updated}
    await _link_farmer_and_field(database, merged)
    missing = _missing_information(merged)
    merged["status"] = "needs_information" if missing else "received"
    merged["missing_information"] = missing
    merged["updated_at"] = datetime.now(timezone.utc)
    stored = _to_storage(merged)
    await database.booking_requests.replace_one({"_id": object_id}, stored)
    stored["_id"] = object_id
    return _request_view(stored)


async def list_booking_requests(
    database: AsyncDatabase,
    farmer_id: str | None = None,
    group_booking_id: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> list[dict]:
    query: dict = {}
    if farmer_id is not None:
        try:
            query["farmer_id"] = ObjectId(farmer_id)
        except InvalidId:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
            ) from None
    if group_booking_id is not None:
        try:
            query["group_booking_id"] = ObjectId(group_booking_id)
        except InvalidId:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_GROUP_BOOKING_ID",
                    "message": "Group booking ID is invalid.",
                },
            ) from None
    cursor = (
        database.booking_requests.find(query)
        .sort("created_at", -1)
        .skip((page - 1) * page_size)
        .limit(page_size)
    )
    documents = await cursor.to_list(length=page_size)
    return [_request_view(document) for document in documents]
