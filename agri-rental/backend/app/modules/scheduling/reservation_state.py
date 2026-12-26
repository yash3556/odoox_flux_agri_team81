from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase


STATE_ID = "dharti-resource-schedule"


async def get_schedule_state(database: AsyncDatabase) -> dict:
    try:
        await database.schedule_state.update_one(
            {"_id": STATE_ID},
            {"$setOnInsert": {"version": 0, "reservations": []}},
            upsert=True,
        )
    except DuplicateKeyError:
        pass
    return await database.schedule_state.find_one({"_id": STATE_ID})


async def replace_if_unchanged(
    database: AsyncDatabase, version: int, reservations: list[dict]
) -> dict | None:
    return await database.schedule_state.find_one_and_update(
        {"_id": STATE_ID, "version": version},
        {
            "$set": {"reservations": reservations},
            "$inc": {"version": 1},
        },
        return_document=ReturnDocument.AFTER,
    )
