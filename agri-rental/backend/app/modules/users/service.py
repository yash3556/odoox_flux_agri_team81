from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.audit import log_audit
from app.core.database import serialize_document
from app.core.permissions import CurrentUser
from app.core.security import hash_password
from app.modules.users.schemas import UserCreate, UserUpdate


def _view(doc: dict) -> dict:
    result = serialize_document(doc)
    result.pop("password_hash", None)
    result["operator_id"] = str(result["operator_id"]) if result.get("operator_id") else None
    result.setdefault("is_active", True)
    return result


async def _validate_operator_id(database: AsyncDatabase, operator_id: str | None) -> ObjectId | None:
    if not operator_id:
        return None
    try:
        oid = ObjectId(operator_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_OPERATOR_ID", "message": "Operator ID is invalid."}) from None
    op = await database.operators.find_one({"_id": oid}, {"_id": 1})
    if op is None:
        raise HTTPException(status_code=404, detail={"code": "OPERATOR_NOT_FOUND", "message": "Linked operator was not found."})
    return oid


async def list_users(database: AsyncDatabase, role: str | None = None) -> list[dict]:
    query = {"role": role} if role else {}
    docs = await database.users.find(query).sort("name", 1).to_list(length=500)
    return [_view(doc) for doc in docs]


async def create_user(database: AsyncDatabase, payload: UserCreate, actor: CurrentUser) -> dict:
    operator_oid = await _validate_operator_id(database, payload.operator_id)
    now = datetime.now(timezone.utc)
    doc = {
        "name": payload.name,
        "phone": payload.phone,
        "password_hash": hash_password(payload.password),
        "role": payload.role,
        "is_active": True,
        "operator_id": operator_oid,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await database.users.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail={"code": "PHONE_EXISTS", "message": "A user with this phone already exists."}) from None
    doc["_id"] = result.inserted_id
    await log_audit(database, "user.created", "user", f"Created {payload.role} user {payload.name}", str(result.inserted_id), actor)
    return _view(doc)


async def update_user(database: AsyncDatabase, user_id: str, payload: UserUpdate, actor: CurrentUser) -> dict:
    try:
        oid = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_USER_ID", "message": "User ID is invalid."}) from None
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE", "message": "Provide at least one change."})
    if "password" in changes:
        pw = changes.pop("password")
        if pw:
            changes["password_hash"] = hash_password(pw)
    if "operator_id" in changes:
        changes["operator_id"] = await _validate_operator_id(database, changes["operator_id"])
    changes["updated_at"] = datetime.now(timezone.utc)
    res = await database.users.update_one({"_id": oid}, {"$set": changes})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail={"code": "USER_NOT_FOUND", "message": "User was not found."})
    doc = await database.users.find_one({"_id": oid})
    await log_audit(database, "user.updated", "user", f"Updated user {doc['name']}", user_id, actor, {k: str(v) for k, v in changes.items() if k != "password_hash"})
    return _view(doc)
