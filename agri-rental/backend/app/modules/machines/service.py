from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.machines.schemas import MachineCreate, MachineUpdate


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"code": "MACHINE_NOT_FOUND", "message": "Machine was not found."},
    )


def _serialize(document: dict) -> dict:
    return serialize_document(document)


async def create_machine(database: AsyncDatabase, payload: MachineCreate) -> dict:
    now = datetime.now(timezone.utc)
    document = {
        "code": payload.code,
        "name": payload.name,
        "machine_type": payload.machine_type,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await database.machines.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail={"code": "MACHINE_CODE_EXISTS", "message": "Machine code is already registered."},
        ) from None
    document["_id"] = result.inserted_id
    return _serialize(document)


async def list_machines(
    database: AsyncDatabase,
    machine_type: str | None = None,
    is_active: bool | None = None,
) -> list[dict]:
    query: dict = {}
    if machine_type is not None:
        query["machine_type"] = machine_type
    if is_active is not None:
        query["is_active"] = is_active
    documents = await database.machines.find(query).sort("code", 1).to_list(length=500)
    return [_serialize(document) for document in documents]


async def update_machine(
    database: AsyncDatabase, machine_id: str, payload: MachineUpdate
) -> dict:
    try:
        object_id = ObjectId(machine_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_MACHINE_ID", "message": "Machine ID is invalid."},
        ) from None
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_MACHINE_UPDATE", "message": "Provide at least one machine change."},
        )
    changes["updated_at"] = datetime.now(timezone.utc)
    result = await database.machines.update_one({"_id": object_id}, {"$set": changes})
    if result.matched_count == 0:
        raise _not_found()
    return _serialize(await database.machines.find_one({"_id": object_id}))
