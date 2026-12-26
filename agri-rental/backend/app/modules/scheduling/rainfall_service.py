from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.scheduling.reservation_state import get_schedule_state
from app.modules.scheduling.schemas import RainfallUpdate
from app.modules.scheduling.travel_service import normalize_village

RAIN_THRESHOLD_MM = 100.0
LOCAL_ZONE = ZoneInfo("Asia/Kolkata")


def _record_view(record: dict, affected_ids: list[str] | None = None) -> dict:
    return {
        "id": str(record["_id"]),
        "village": record["village"],
        "day": date.fromisoformat(record["day"]),
        "rainfall_mm": record["rainfall_mm"],
        "threshold_mm": RAIN_THRESHOLD_MM,
        "threshold_reached": record["rainfall_mm"] >= RAIN_THRESHOLD_MM,
        "source_note": record.get("source_note"),
        "affected_reservation_ids": affected_ids or [],
        "updated_at": record["updated_at"],
    }


def _affected_reservations(state: dict, village_key: str, day: str) -> list[str]:
    return [
        str(item["_id"])
        for item in state["reservations"]
        if item.get("status") == "scheduled"
        and " ".join(item["village"].split()).casefold() == village_key
        and item["starts_at"].astimezone(LOCAL_ZONE).date().isoformat() == day
    ]


async def record_daily_rainfall(
    database: AsyncDatabase,
    village: str,
    day: date,
    payload: RainfallUpdate,
    actor_id: str,
) -> dict:
    village_name, village_key = normalize_village(village)
    try:
        actor_oid = ObjectId(actor_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_STAFF_ID", "message": "Staff ID is invalid."},
        ) from None
    query = {"village_key": village_key, "day": day.isoformat()}
    now = datetime.now(timezone.utc)
    existing = await database.rainfall_records.find_one(query)
    values = {
        "village": village_name,
        "village_key": village_key,
        "day": day.isoformat(),
        "rainfall_mm": payload.rainfall_mm,
        "source_note": payload.source_note,
        "updated_by": actor_oid,
        "updated_at": now,
    }
    update: dict = {"$set": values, "$setOnInsert": {"created_at": now}}
    if existing is not None:
        update["$push"] = {
            "correction_history": {
                "previous_mm": existing["rainfall_mm"],
                "new_mm": payload.rainfall_mm,
                "changed_by": actor_oid,
                "changed_at": now,
                "source_note": payload.source_note,
            }
        }
    try:
        await database.rainfall_records.update_one(query, update, upsert=True)
    except DuplicateKeyError:
        existing = await database.rainfall_records.find_one(query)
        if existing is None:
            raise
        update["$push"] = {
            "correction_history": {
                "previous_mm": existing["rainfall_mm"],
                "new_mm": payload.rainfall_mm,
                "changed_by": actor_oid,
                "changed_at": now,
                "source_note": payload.source_note,
            }
        }
        await database.rainfall_records.update_one(query, update)
    record = await database.rainfall_records.find_one(query)
    affected_ids: list[str] = []
    if record["rainfall_mm"] >= RAIN_THRESHOLD_MM:
        state = await get_schedule_state(database)
        affected_ids = _affected_reservations(state, village_key, day.isoformat())
    return _record_view(record, affected_ids)


async def list_rainfall(
    database: AsyncDatabase,
    start_day: date,
    end_day: date,
    village: str | None = None,
) -> list[dict]:
    if start_day > end_day:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_RAINFALL_RANGE", "message": "Start day must not be after end day."},
        )
    query: dict = {"day": {"$gte": start_day.isoformat(), "$lte": end_day.isoformat()}}
    if village:
        _, village_key = normalize_village(village)
        query["village_key"] = village_key
    records = await database.rainfall_records.find(query).sort(
        [("day", 1), ("village_key", 1)]
    ).to_list(length=5000)
    state = await get_schedule_state(database)
    return [
        _record_view(
            record,
            _affected_reservations(state, record["village_key"], record["day"])
            if record["rainfall_mm"] >= RAIN_THRESHOLD_MM
            else [],
        )
        for record in records
    ]
