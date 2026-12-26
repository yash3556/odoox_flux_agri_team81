from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.scheduling.schemas import TravelTimeUpdate, VillagePair, normalize_village


async def set_travel_time(
    database: AsyncDatabase,
    pair: VillagePair,
    payload: TravelTimeUpdate,
    actor_id: str,
) -> dict:
    from_name, from_key = normalize_village(pair.from_village)
    to_name, to_key = normalize_village(pair.to_village)
    if from_key == to_key:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "SAME_VILLAGE_TRAVEL_IS_ZERO",
                "message": "Same-village travel is zero minutes and cannot be configured.",
            },
        )
    now = datetime.now(timezone.utc)
    document = {
        "from_village": from_name,
        "from_key": from_key,
        "to_village": to_name,
        "to_key": to_key,
        "travel_minutes": payload.travel_minutes,
        "updated_at": now,
        "updated_by": ObjectId(actor_id),
    }
    await database.village_travel_times.update_one(
        {"from_key": from_key, "to_key": to_key}, {"$set": document}, upsert=True
    )
    return {
        "from_village": from_name,
        "to_village": to_name,
        "travel_minutes": payload.travel_minutes,
        "configured": True,
        "updated_at": now,
    }


async def get_travel_time(database: AsyncDatabase, pair: VillagePair) -> dict:
    from_name, from_key = normalize_village(pair.from_village)
    to_name, to_key = normalize_village(pair.to_village)
    if from_key == to_key:
        return {
            "from_village": from_name,
            "to_village": to_name,
            "travel_minutes": 0,
            "configured": False,
            "updated_at": None,
        }
    document = await database.village_travel_times.find_one(
        {"from_key": from_key, "to_key": to_key}
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "VILLAGE_TRAVEL_TIME_NOT_CONFIGURED",
                "message": f"Travel time from '{from_name}' to '{to_name}' is not configured.",
                "from_village": from_name,
                "to_village": to_name,
            },
        )
    return {
        "from_village": document["from_village"],
        "to_village": document["to_village"],
        "travel_minutes": document["travel_minutes"],
        "configured": True,
        "updated_at": document["updated_at"],
    }


async def list_travel_times(database: AsyncDatabase) -> list[dict]:
    documents = await database.village_travel_times.find({}).sort(
        [("from_key", 1), ("to_key", 1)]
    ).to_list(length=1000)
    return [
        {
            "from_village": document["from_village"],
            "to_village": document["to_village"],
            "travel_minutes": document["travel_minutes"],
            "configured": True,
            "updated_at": document["updated_at"],
        }
        for document in documents
    ]


async def resolve_travel_minutes(
    database: AsyncDatabase, from_village: str, to_village: str
) -> int:
    from_name, from_key = normalize_village(from_village)
    to_name, to_key = normalize_village(to_village)
    if from_key == to_key:
        return 0
    pair = await database.village_travel_times.find_one(
        {"from_key": from_key, "to_key": to_key}
    )
    if pair is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "VILLAGE_TRAVEL_TIME_NOT_CONFIGURED",
                "message": f"Travel time from '{from_name}' to '{to_name}' is not configured.",
                "from_village": from_name,
                "to_village": to_name,
            },
        )
    return pair["travel_minutes"]
