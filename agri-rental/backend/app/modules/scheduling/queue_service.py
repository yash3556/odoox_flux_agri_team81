from datetime import date, datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.bookings.service import _request_view
from app.modules.scheduling.reservation_state import get_schedule_state

SCHEDULABLE_TYPES = {
    "tractor_rotavator",
    "seed_drill",
    "combine_harvester",
    "straw_reaper",
}


async def list_queue(
    database: AsyncDatabase, requested_date: date | None = None
) -> list[dict]:
    state = await get_schedule_state(database)
    reserved_ids = {
        str(item["booking_request_id"])
        for item in state["reservations"]
        if item.get("status") == "scheduled"
    }
    documents = await database.booking_requests.find(
        {"status": {"$in": ["received", "reviewed"]}}
    ).to_list(length=5000)
    ready = []
    for document in documents:
        if (
            document.get("rental_type") not in SCHEDULABLE_TYPES
            or document.get("requested_date") is None
            or str(document["_id"]) in reserved_ids
        ):
            continue
        if requested_date and document["requested_date"] != requested_date.isoformat():
            continue
        ready.append(document)
    ready.sort(key=_queue_key)
    return [
        {
            "position": position,
            "request": _request_view(document),
            "override_reason": (document.get("queue_override") or {}).get("reason"),
        }
        for position, document in enumerate(ready, start=1)
    ]


def _queue_key(document: dict) -> tuple:
    override = document.get("queue_override")
    if override:
        return 0, override["at"], document["created_at"], str(document["_id"])
    return 1, document["created_at"], document["created_at"], str(document["_id"])


async def override_queue_position(
    database: AsyncDatabase,
    request_id: str,
    reason: str,
    admin_id: str,
) -> dict:
    try:
        identifier = ObjectId(request_id)
        admin_oid = ObjectId(admin_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_ID", "message": "Booking request or admin ID is invalid."},
        ) from None
    request = await database.booking_requests.find_one({"_id": identifier})
    if (
        request is None
        or request.get("status") not in {"received", "reviewed"}
        or request.get("rental_type") not in SCHEDULABLE_TYPES
        or not request.get("requested_date")
    ):
        raise HTTPException(
            status_code=404,
            detail={"code": "QUEUE_REQUEST_NOT_FOUND", "message": "Ready queue request was not found."},
        )
    state = await get_schedule_state(database)
    if any(
        item.get("status") == "scheduled"
        and item["booking_request_id"] == identifier
        for item in state["reservations"]
    ):
        raise HTTPException(
            status_code=409,
            detail={"code": "REQUEST_ALREADY_SCHEDULED", "message": "Scheduled requests cannot be overridden."},
        )
    updated_at = datetime.now(timezone.utc)
    await database.booking_requests.update_one(
        {"_id": identifier},
        {
            "$set": {
                "queue_override": {
                    "reason": reason,
                    "by": admin_oid,
                    "at": updated_at,
                },
                "updated_at": updated_at,
            },
            "$push": {
                "queue_override_history": {
                    "reason": reason,
                    "by": admin_oid,
                    "at": updated_at,
                }
            },
        },
    )
    updated = await database.booking_requests.find_one({"_id": identifier})
    return {
        "request": _request_view(updated),
        "override_reason": reason,
        "overridden_at": updated_at,
    }
