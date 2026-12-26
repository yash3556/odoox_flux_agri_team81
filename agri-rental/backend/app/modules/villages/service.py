from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.audit import log_audit
from app.core.database import serialize_document
from app.core.permissions import CurrentUser
from app.modules.villages.schemas import VillageCreate, VillageUpdate


def _village_key(name: str, district: str) -> str:
    return f"{' '.join(name.split()).casefold()}::{' '.join(district.split()).casefold()}"


async def list_villages(
    database: AsyncDatabase,
    search: str | None = None,
    is_active: bool | None = None,
) -> list[dict]:
    query: dict = {}
    if is_active is not None:
        query["is_active"] = is_active
    if search and search.strip():
        pattern = search.strip()
        query["$or"] = [
            {"name": {"$regex": pattern, "$options": "i"}},
            {"tehsil": {"$regex": pattern, "$options": "i"}},
            {"district": {"$regex": pattern, "$options": "i"}},
        ]
    docs = await database.villages.find(query).sort("name", 1).to_list(length=500)
    farmers = await database.farmers.find({}, {"village": 1}).to_list(length=5000)
    counts: dict[str, int] = {}
    for farmer in farmers:
        v = " ".join((farmer.get("village") or "").split()).casefold()
        counts[v] = counts.get(v, 0) + 1
    results = []
    for doc in docs:
        item = serialize_document(doc)
        item.pop("village_key", None)
        item["farmer_count"] = counts.get(" ".join(doc["name"].split()).casefold(), 0)
        results.append(item)
    return results


async def create_village(database: AsyncDatabase, payload: VillageCreate, actor: CurrentUser) -> dict:
    now = datetime.now(timezone.utc)
    doc = payload.model_dump()
    doc["village_key"] = _village_key(payload.name, payload.district)
    doc["is_active"] = True
    doc["created_at"] = now
    doc["updated_at"] = now
    try:
        res = await database.villages.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail={"code": "VILLAGE_EXISTS", "message": "Village already exists in this district."}) from None
    doc["_id"] = res.inserted_id
    await log_audit(database, "village.created", "village", f"Added village {payload.name}", str(res.inserted_id), actor)
    item = serialize_document(doc)
    item.pop("village_key", None)
    item["farmer_count"] = 0
    return item


async def update_village(database: AsyncDatabase, village_id: str, payload: VillageUpdate, actor: CurrentUser) -> dict:
    try:
        oid = ObjectId(village_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_VILLAGE_ID", "message": "Village ID is invalid."}) from None
    existing = await database.villages.find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=404, detail={"code": "VILLAGE_NOT_FOUND", "message": "Village was not found."})
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE", "message": "Provide at least one change."})
    new_name = changes.get("name", existing["name"])
    new_district = changes.get("district", existing["district"])
    changes["village_key"] = _village_key(new_name, new_district)
    changes["updated_at"] = datetime.now(timezone.utc)
    try:
        await database.villages.update_one({"_id": oid}, {"$set": changes})
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail={"code": "VILLAGE_EXISTS", "message": "Village name already exists in this district."}) from None
    doc = await database.villages.find_one({"_id": oid})
    await log_audit(database, "village.updated", "village", f"Updated village {doc['name']}", village_id, actor)
    item = serialize_document(doc)
    item.pop("village_key", None)
    item["farmer_count"] = 0
    return item
