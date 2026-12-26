from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.notifications.service import enqueue_notification
from app.modules.scheduling.reservation_checks import validate_reservation
from app.modules.scheduling.reservation_service import _view
from app.modules.scheduling.reservation_state import (
    get_schedule_state,
    replace_if_unchanged,
)
from app.modules.scheduling.schemas import ManualRescheduleCreate
from app.modules.scheduling.travel_service import normalize_village

LOCAL_ZONE = ZoneInfo("Asia/Kolkata")
RAIN_THRESHOLD_MM = 100.0


async def manually_reschedule(
    database: AsyncDatabase,
    reservation_id: str,
    payload: ManualRescheduleCreate,
    actor_id: str,
) -> dict:
    try:
        reservation_oid = ObjectId(reservation_id)
        actor_oid = ObjectId(actor_id)
        booking_oid = ObjectId(payload.booking_request_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_RESCHEDULE_ID", "message": "Reservation, booking, or staff ID is invalid."},
        ) from None

    for _ in range(12):
        state = await get_schedule_state(database)
        previous = next(
            (
                item for item in state["reservations"]
                if item["_id"] == reservation_oid and item.get("status") == "scheduled"
            ),
            None,
        )
        if previous is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "RESERVATION_NOT_FOUND", "message": "Active reservation was not found."},
            )
        if previous["booking_request_id"] != booking_oid:
            raise HTTPException(
                status_code=422,
                detail={"code": "RESCHEDULE_BOOKING_MISMATCH", "message": "Booking request does not match the reservation."},
            )
        remaining = [
            item for item in state["reservations"] if item["_id"] != reservation_oid
        ]
        new_day = payload.starts_at.astimezone(LOCAL_ZONE).date()
        candidate = await validate_reservation(
            database, payload, remaining, requested_date_override=new_day
        )
        candidate["_id"] = reservation_oid
        candidate["created_at"] = previous["created_at"]
        candidate["agreed_rate_paise"] = previous["agreed_rate_paise"]
        candidate["agreed_rate_basis"] = previous["agreed_rate_basis"]
        candidate["rate_source"] = previous["rate_source"]
        candidate["rainfall_flags"] = [
            {**flag, "staff_rescheduled": True}
            for flag in previous.get("rainfall_flags", [])
        ]
        await _preserve_rainfall_flag(database, previous, candidate)
        rescheduled_at = datetime.now(timezone.utc)
        candidate["reschedule_history"] = [
            *previous.get("reschedule_history", []),
            {
                "from_starts_at": previous["starts_at"],
                "from_ends_at": previous["ends_at"],
                "to_starts_at": candidate["starts_at"],
                "to_ends_at": candidate["ends_at"],
                "reason": payload.reason,
                "changed_by": actor_oid,
                "changed_at": rescheduled_at,
            },
        ]
        updated_state = await replace_if_unchanged(
            database,
            state["version"],
            [*remaining, candidate],
        )
        if updated_state is None:
            continue
        await _notify_reschedule(database, previous, candidate)
        return _view(candidate)
    raise HTTPException(
        status_code=409,
        detail={"code": "SCHEDULE_CONTENTION", "message": "Schedule changed repeatedly; reload and retry."},
    )


async def _preserve_rainfall_flag(
    database: AsyncDatabase, previous: dict, candidate: dict
) -> None:
    old_day = previous["starts_at"].astimezone(LOCAL_ZONE).date().isoformat()
    _, village_key = normalize_village(previous["village"])
    reading = await database.rainfall_records.find_one(
        {"village_key": village_key, "day": old_day}
    )
    if reading is None or reading["rainfall_mm"] < RAIN_THRESHOLD_MM:
        return
    rainfall_key = str(reading["_id"])
    flags = candidate["rainfall_flags"]
    if not any(flag["rainfall_key"] == rainfall_key for flag in flags):
        flags.append(
            {
                "rainfall_key": rainfall_key,
                "village": reading["village"],
                "day": reading["day"],
                "rainfall_mm": reading["rainfall_mm"],
                "threshold_mm": RAIN_THRESHOLD_MM,
                "staff_rescheduled": True,
            }
        )


async def _notify_reschedule(
    database: AsyncDatabase, previous: dict, candidate: dict
) -> None:
    booking = await database.booking_requests.find_one(
        {"_id": candidate["booking_request_id"]}
    )
    old_day = previous["starts_at"].astimezone(LOCAL_ZONE).date()
    new_day = candidate["starts_at"].astimezone(LOCAL_ZONE).date()
    await enqueue_notification(
        database,
        "booking_rescheduled",
        booking.get("contact_mobile") if booking else None,
        booking.get("contact_name") if booking else None,
        "booking_request",
        str(candidate["booking_request_id"]),
        candidate["rental_type"],
        old_day,
        new_day,
        candidate["starts_at"],
        candidate["ends_at"],
    )
