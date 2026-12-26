from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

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


def _view(document: dict) -> dict:
    res = serialize_document(document)
    if res.get("assigned_machine_id") is not None:
        res["assigned_machine_id"] = str(res["assigned_machine_id"])
    res.setdefault("employment_type", "permanent")
    res.setdefault("wage_type", "monthly")
    res.setdefault("wage_rate_paise", 0)
    return res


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
    document = payload.model_dump()
    if document.get("assigned_machine_id"):
        try:
            document["assigned_machine_id"] = ObjectId(document["assigned_machine_id"])
        except InvalidId:
            raise HTTPException(status_code=400, detail={"code": "INVALID_MACHINE_ID", "message": "Machine ID is invalid."}) from None
    document.update({"is_active": True, "shifts": [], "created_at": now, "updated_at": now})
    try:
        result = await database.operators.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail={"code": "EMPLOYEE_CODE_EXISTS", "message": "Employee code is already registered."},
        ) from None
    document["_id"] = result.inserted_id
    return _view(document)


async def list_operators(database: AsyncDatabase, is_active: bool | None = None) -> list[dict]:
    query = {} if is_active is None else {"is_active": is_active}
    documents = await database.operators.find(query).sort("employee_code", 1).to_list(length=500)
    return [_view(document) for document in documents]


async def update_operator(database: AsyncDatabase, operator_id: str, payload: OperatorUpdate) -> dict:
    identifier = _operator_id(operator_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_OPERATOR_UPDATE", "message": "Provide at least one operator change."},
        )
    if changes.get("assigned_machine_id"):
        try:
            changes["assigned_machine_id"] = ObjectId(changes["assigned_machine_id"])
        except InvalidId:
            raise HTTPException(status_code=400, detail={"code": "INVALID_MACHINE_ID", "message": "Machine ID is invalid."}) from None
    changes["updated_at"] = datetime.now(timezone.utc)
    result = await database.operators.update_one({"_id": identifier}, {"$set": changes})
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail={"code": "OPERATOR_NOT_FOUND", "message": "Operator was not found."},
        )
    return _view(await database.operators.find_one({"_id": identifier}))


async def get_operator_shifts(database: AsyncDatabase, operator_id: str) -> dict:
    identifier = _operator_id(operator_id)
    operator = await _require_operator(database, identifier)
    return {
        "operator_id": str(operator["_id"]),
        "shifts": operator.get("shifts", []),
        "updated_at": operator.get("updated_at") or datetime.now(timezone.utc),
    }


async def set_operator_shifts(database: AsyncDatabase, operator_id: str, payload: ShiftSchedule) -> dict:
    identifier = _operator_id(operator_id)
    operator = await _require_operator(database, identifier)
    now = datetime.now(timezone.utc)
    shifts = [shift.model_dump(mode="json") for shift in payload.shifts]
    await database.operators.update_one({"_id": identifier}, {"$set": {"shifts": shifts, "updated_at": now}})
    return {"operator_id": str(operator["_id"]), "shifts": shifts, "updated_at": now}


async def list_operator_leaves(database: AsyncDatabase, operator_id: str) -> list[dict]:
    identifier = _operator_id(operator_id)
    await _require_operator(database, identifier)
    documents = await database.operator_leaves.find({"operator_id": identifier}).sort("starts_at", 1).to_list(length=500)
    return [{**serialize_document(d), "operator_id": str(d["operator_id"])} for d in documents]


async def add_operator_leave(database: AsyncDatabase, operator_id: str, payload: OperatorLeaveCreate) -> dict:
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
    return {**serialize_document(document), "operator_id": str(identifier)}


async def delete_operator_leave(database: AsyncDatabase, operator_id: str, leave_id: str) -> None:
    op_oid = _operator_id(operator_id)
    try:
        leave_oid = ObjectId(leave_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_LEAVE_ID", "message": "Leave ID is invalid."}) from None
    result = await database.operator_leaves.delete_one({"_id": leave_oid, "operator_id": op_oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail={"code": "LEAVE_NOT_FOUND", "message": "Leave record was not found."})


async def update_operator_leave(
    database: AsyncDatabase, operator_id: str, leave_id: str, payload: OperatorLeaveCreate
) -> dict:
    op_oid = _operator_id(operator_id)
    try:
        leave_oid = ObjectId(leave_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": "INVALID_LEAVE_ID", "message": "Leave ID is invalid."}) from None
    changes = {
        "starts_at": payload.starts_at.astimezone(timezone.utc),
        "ends_at": payload.ends_at.astimezone(timezone.utc),
        "reason": payload.reason,
        "updated_at": datetime.now(timezone.utc),
    }
    result = await database.operator_leaves.update_one({"_id": leave_oid, "operator_id": op_oid}, {"$set": changes})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail={"code": "LEAVE_NOT_FOUND", "message": "Leave record was not found."})
    doc = await database.operator_leaves.find_one({"_id": leave_oid})
    return {**serialize_document(doc), "operator_id": str(op_oid)}


async def get_operator_detail(database: AsyncDatabase, operator_id: str) -> dict:
    identifier = _operator_id(operator_id)
    operator = await _require_operator(database, identifier)
    jobs = await database.jobs.find({"operator_id": identifier}).sort("scheduled_starts_at", -1).to_list(length=100)
    leaves = await list_operator_leaves(database, operator_id)
    attendance = await database.operator_attendance.find({"operator_id": identifier}).sort("day", -1).to_list(length=60)
    wages = await database.operator_wages.find({"operator_id": identifier}).sort("created_at", -1).to_list(length=50)
    completed = [j for j in jobs if j.get("status") in {"completed", "farmer_confirmed", "billed"}]
    def _clean(items: list[dict]) -> list[dict]:
        out = []
        for item in items:
            row = serialize_document(item)
            for k, v in list(row.items()):
                if isinstance(v, ObjectId):
                    row[k] = str(v)
                elif isinstance(v, list):
                    row[k] = [str(x) if isinstance(x, ObjectId) else x for x in v]
            out.append(row)
        return out
    total_earned = sum(int(w.get("earned_paise", 0)) for w in wages)
    total_paid = sum(int(w.get("paid_paise", 0)) + int(w.get("advance_paise", 0)) for w in wages)
    return {
        "operator": _view(operator),
        "shifts": operator.get("shifts", []),
        "leaves": leaves,
        "summary": {
            "total_jobs": len(jobs),
            "completed_jobs": len(completed),
            "total_earned_paise": total_earned,
            "total_paid_paise": total_paid,
            "outstanding_wage_paise": max(0, total_earned - total_paid),
        },
        "jobs": _clean(jobs),
        "attendance": _clean(attendance),
        "wages": _clean(wages),
    }
