import asyncio

from bson import ObjectId
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from app.modules.machines.schemas import MachineCreate, MachineUpdate
from app.modules.machines.service import create_machine, list_machines, update_machine


class Cursor:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    def sort(self, key: str, direction: int) -> "Cursor":
        self.documents.sort(key=lambda document: document[key], reverse=direction < 0)
        return self

    async def to_list(self, length: int) -> list[dict]:
        return self.documents[:length]


class Machines:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def insert_one(self, document: dict):
        if any(saved["code"] == document["code"] for saved in self.documents):
            raise DuplicateKeyError("duplicate machine code")
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    def find(self, query: dict) -> Cursor:
        return Cursor(
            [
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ]
        )

    async def update_one(self, query: dict, update: dict):
        document = next(
            (item for item in self.documents if item["_id"] == query["_id"]), None
        )
        if document is not None:
            document.update(update["$set"])
        return type("UpdateResult", (), {"matched_count": int(document is not None)})()

    async def find_one(self, query: dict):
        return next(
            (item for item in self.documents if item["_id"] == query["_id"]), None
        )


class FakeDatabase:
    def __init__(self) -> None:
        self.machines = Machines()


def test_machine_code_is_normalized_unique_and_machine_can_be_deactivated() -> None:
    database = FakeDatabase()
    machine = asyncio.run(
        create_machine(
            database,
            MachineCreate(code=" tr-01 ", name=" Tractor One ", machine_type="tractor"),
        )
    )

    assert machine["code"] == "TR-01"
    assert machine["name"] == "Tractor One"
    assert asyncio.run(list_machines(database, "tractor", True))[0]["id"] == machine["id"]

    try:
        asyncio.run(
            create_machine(
                database,
                MachineCreate(code="TR-01", name="Duplicate", machine_type="tractor"),
            )
        )
    except HTTPException as error:
        assert error.status_code == 409
    else:
        raise AssertionError("duplicate machine code was accepted")

    updated = asyncio.run(
        update_machine(database, machine["id"], MachineUpdate(is_active=False))
    )
    assert updated["is_active"] is False
    assert asyncio.run(list_machines(database, is_active=True)) == []
