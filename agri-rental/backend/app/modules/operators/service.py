from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.operators.schemas import (
    OperatorCreate,
    OperatorLeaveCreate,
    OperatorUpdate,
    ShiftSchedule,
)


def _operator_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_OPERATOR_ID", "message": "Operator ID is invalid."},
        ) from None


async def _require_operator(database: AsyncDatabase, operator_id: ObjectId) -> dict:
    operator = await database.operators.find_one({"_id": operator_id})
    if operator is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "OPERATOR_NOT_FOUND", "message": "Operator was not found."},
        )
    return operator


async def create_operator(database: AsyncDatabase, payload: OperatorCreate) -> dict:
    now = datetime.now(timezone.utc)
    document = {
        "employee_code": payload.employee_code,
        "name": payload.name,
        "is_active": True,
        "shifts": [],
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await database.operators.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail={"code": "EMPLOYEE_CODE_EXISTS", "message": "Employee code is already registered."},
        ) from None
    document["_id"] = result.inserted_id
    return serialize_document(document)


async def list_operators(
    database: AsyncDatabase, is_active: bool | None = None
) -> list[dict]:
    query = {} if is_active is None else {"is_active": is_active}
    documents = await database.operators.find(query).sort("employee_code", 1).to_list(length=500)
    return [serialize_document(document) for document in documents]


async def update_operator(
    database: AsyncDatabase, operator_id: str, payload: OperatorUpdate
) -> dict:
    identifier = _operator_id(operator_id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_OPERATOR_UPDATE", "message": "Provide at least one operator change."},
        )
    changes["updated_at"] = datetime.now(timezone.utc)
    result = await database.operators.update_one({"_id": identifier}, {"$set": changes})
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail={"code": "OPERATOR_NOT_FOUND", "message": "Operator was not found."},
        )
    return serialize_document(await database.operators.find_one({"_id": identifier}))


async def set_operator_shifts(
    database: AsyncDatabase, operator_id: str, payload: ShiftSchedule
) -> dict:
    identifier = _operator_id(operator_id)
    operator = await _require_operator(database, identifier)
    now = datetime.now(timezone.utc)
    shifts = [shift.model_dump(mode="json") for shift in payload.shifts]
    await database.operators.update_one(
        {"_id": identifier}, {"$set": {"shifts": shifts, "updated_at": now}}
    )
    return {"operator_id": str(operator["_id"]), "shifts": shifts, "updated_at": now}


async def list_operator_leaves(database: AsyncDatabase, operator_id: str) -> list[dict]:
    identifier = _operator_id(operator_id)
    await _require_operator(database, identifier)
    documents = await database.operator_leaves.find({"operator_id": identifier}).sort(
        "starts_at", 1
    ).to_list(length=500)
    return [serialize_document(document) for document in documents]


async def add_operator_leave(
    database: AsyncDatabase, operator_id: str, payload: OperatorLeaveCreate
) -> dict:
    identifier = _operator_id(operator_id)
    await _require_operator(database, identifier)
    now = datetime.now(timezone.utc)
    document = {
        "operator_id": identifier,
        "starts_at": payload.starts_at.astimezone(timezone.utc),
        "ends_at": payload.ends_at.astimezone(timezone.utc),
        "reason": payload.reason,
        "created_at": now,
    }
    result = await database.operator_leaves.insert_one(document)
    document["_id"] = result.inserted_id
    return serialize_document(document)
