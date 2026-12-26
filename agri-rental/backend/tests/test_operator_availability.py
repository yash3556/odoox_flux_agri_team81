import asyncio
from datetime import datetime, time, timezone

import pytest
from bson import ObjectId
from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from app.modules.operators.schemas import (
    OperatorCreate,
    OperatorLeaveCreate,
    ShiftSchedule,
)
from app.modules.operators.service import (
    add_operator_leave,
    create_operator,
    list_operator_leaves,
    set_operator_shifts,
)


class Cursor:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    def sort(self, key: str, direction: int) -> "Cursor":
        self.documents.sort(key=lambda document: document[key], reverse=direction < 0)
        return self

    async def to_list(self, length: int) -> list[dict]:
        return self.documents[:length]


class Operators:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def insert_one(self, document: dict):
        if any(item["employee_code"] == document["employee_code"] for item in self.documents):
            raise DuplicateKeyError("duplicate operator code")
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    async def find_one(self, query: dict):
        return next((item for item in self.documents if item["_id"] == query["_id"]), None)

    async def update_one(self, query: dict, update: dict):
        document = await self.find_one(query)
        if document is not None:
            document.update(update["$set"])
        return type("UpdateResult", (), {"matched_count": int(document is not None)})()

    def find(self, query: dict) -> Cursor:
        return Cursor(
            [
                item
                for item in self.documents
                if all(item.get(key) == value for key, value in query.items())
            ]
        )


class Leaves:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def insert_one(self, document: dict):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    def find(self, query: dict) -> Cursor:
        return Cursor([item for item in self.documents if item["operator_id"] == query["operator_id"]])


class FakeDatabase:
    def __init__(self) -> None:
        self.operators = Operators()
        self.operator_leaves = Leaves()


def test_operator_shifts_reject_overlap_and_leave_is_saved_in_utc() -> None:
    with pytest.raises(ValidationError):
        ShiftSchedule(
            shifts=[
                {"weekday": 1, "starts_at": "08:00", "ends_at": "12:00"},
                {"weekday": 1, "starts_at": "11:00", "ends_at": "14:00"},
            ]
        )

    database = FakeDatabase()
    operator = asyncio.run(
        create_operator(database, OperatorCreate(employee_code=" op-01 ", name=" Asha "))
    )
    shift_result = asyncio.run(
        set_operator_shifts(
            database,
            operator["id"],
            ShiftSchedule(
                shifts=[
                    {"weekday": 0, "starts_at": "08:00", "ends_at": "12:00"},
                    {"weekday": 0, "starts_at": "13:00", "ends_at": "17:00"},
                ]
            ),
        )
    )
    assert len(shift_result["shifts"]) == 2

    leave = asyncio.run(
        add_operator_leave(
            database,
            operator["id"],
            OperatorLeaveCreate(
                starts_at=datetime(2027, 6, 10, 8, tzinfo=timezone.utc),
                ends_at=datetime(2027, 6, 10, 12, tzinfo=timezone.utc),
                reason=" Medical appointment ",
            ),
        )
    )
    listed = asyncio.run(list_operator_leaves(database, operator["id"]))
    assert leave["reason"] == "Medical appointment"
    assert leave["starts_at"].utcoffset().total_seconds() == 0
    assert len(listed) == 1


def test_operator_leave_requires_timezone_and_positive_interval() -> None:
    with pytest.raises(ValidationError):
        OperatorLeaveCreate(
            starts_at=datetime(2027, 6, 10, 8),
            ends_at=datetime(2027, 6, 10, 12),
        )
    with pytest.raises(ValidationError):
        OperatorLeaveCreate(
            starts_at=datetime(2027, 6, 10, 12, tzinfo=timezone.utc),
            ends_at=datetime(2027, 6, 10, 8, tzinfo=timezone.utc),
        )
