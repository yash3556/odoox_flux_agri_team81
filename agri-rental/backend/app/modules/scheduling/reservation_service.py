from datetime import date, datetime
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.scheduling.queue_service import list_queue
from app.modules.scheduling.reservation_checks import validate_reservation
from app.modules.scheduling.reservation_state import (
    get_schedule_state,
    replace_if_unchanged,
)
from app.modules.scheduling.schemas import ReservationCreate

LOCAL_ZONE = ZoneInfo("Asia/Kolkata")


def _view(reservation: dict) -> dict:
    return {
        "id": str(reservation["_id"]),
        "booking_request_id": str(reservation["booking_request_id"]),
        "rental_type": reservation["rental_type"],
        "village": reservation["village"],
        "machine_ids": [str(value) for value in reservation["machine_ids"]],
        "operator_id": str(reservation["operator_id"]),
        "starts_at": reservation["starts_at"],
        "ends_at": reservation["ends_at"],
        "agreed_rate_paise": reservation["agreed_rate_paise"],
        "agreed_rate_basis": reservation["agreed_rate_basis"],
        "rate_source": reservation["rate_source"],
        "status": reservation["status"],
        "rainfall_flags": reservation.get("rainfall_flags", []),
    }


async def _ensure_queue_turn(database: AsyncDatabase, booking_id: str, day: date) -> None:
    entries = await list_queue(database, day)
    if not entries or entries[0]["request"]["id"] != booking_id:
        first_id = entries[0]["request"]["id"] if entries else None
        raise HTTPException(
            status_code=409,
            detail={
                "code": "FCFS_QUEUE_ORDER",
                "message": "Only the first eligible request for this day can be scheduled without an admin override.",
                "first_request_id": first_id,
            },
        )


async def create_reservation(
    database: AsyncDatabase, payload: ReservationCreate
) -> dict:
    try:
        booking_oid = ObjectId(payload.booking_request_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_BOOKING_REQUEST_ID", "message": "Booking request ID is invalid."},
        ) from None
    local_day = payload.starts_at.astimezone(LOCAL_ZONE).date()
    for _ in range(12):
        state = await get_schedule_state(database)
        already_scheduled = next(
            (
                item
                for item in state["reservations"]
                if item.get("status") == "scheduled"
                and item["booking_request_id"] == booking_oid
            ),
            None,
        )
        if already_scheduled:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "REQUEST_ALREADY_SCHEDULED",
                    "message": "This booking request already has a reservation.",
                },
            )
        reservation = await validate_reservation(database, payload, state["reservations"])
        await _ensure_queue_turn(database, payload.booking_request_id, local_day)
        # A single schedule document is the atomic boundary; no replica-set transaction is needed.
        updated = await replace_if_unchanged(
            database, state["version"], [*state["reservations"], reservation]
        )
        if updated is not None:
            return _view(reservation)
    raise HTTPException(
        status_code=409,
        detail={
            "code": "SCHEDULE_CONTENTION",
            "message": "The schedule changed repeatedly; reload the queue and try again.",
        },
    )


async def list_reservations_for_day(
    database: AsyncDatabase, day: date | None = None
) -> list[dict]:
    state = await get_schedule_state(database)
    existing_job_res_ids: set[str] = set()
    if hasattr(database, "jobs"):
        job_docs = await database.jobs.find({}, {"reservation_id": 1}).to_list(length=5000)
        existing_job_res_ids = {
            str(doc["reservation_id"]) for doc in job_docs if doc.get("reservation_id") is not None
        }
    items = []
    for item in state["reservations"]:
        if item.get("status") != "scheduled":
            continue
        if day is not None and item["starts_at"].astimezone(LOCAL_ZONE).date() != day:
            continue
        view = _view(item)
        view["has_job"] = view["id"] in existing_job_res_ids
        items.append(view)
    items.sort(key=lambda r: r["starts_at"])
    return items
