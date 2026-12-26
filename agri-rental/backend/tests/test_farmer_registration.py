import asyncio
from datetime import datetime

import pytest
from bson import ObjectId
from fastapi import HTTPException
from pydantic import SecretStr
from pymongo.errors import DuplicateKeyError

from app.core.config import Settings
from app.core.security import create_access_token, hash_password, verify_password
import app.core.security as security
from app.modules.farmers.schemas import FarmerCreate, FarmerUpdate
from app.modules.farmers.service import (
    find_farmer_by_mobile,
    register_farmer,
    update_farmer_profile,
)
from app.utils.phone import normalize_indian_mobile


class InsertResult:
    def __init__(self, inserted_id: ObjectId) -> None:
        self.inserted_id = inserted_id


class FarmerCollection:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def insert_one(self, document: dict) -> InsertResult:
        if any(saved["mobile"] == document["mobile"] for saved in self.documents):
            raise DuplicateKeyError("duplicate mobile")
        inserted_id = ObjectId()
        self.documents.append({**document, "_id": inserted_id})
        return InsertResult(inserted_id)

    async def find_one(self, query: dict) -> dict | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

    async def update_one(self, query: dict, update: dict):
        document = await self.find_one(query)
        if document is None:
            return type("UpdateResult", (), {"matched_count": 0})()
        document.update(update["$set"])
        return type("UpdateResult", (), {"matched_count": 1})()


class FakeDatabase:
    def __init__(self) -> None:
        self.farmers = FarmerCollection()
        self.notification_outbox = FarmerCollection()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("9876543210", "9876543210"),
        ("+91 98765 43210", "9876543210"),
        ("09876543210", "9876543210"),
        ("+91-98765-43210", "9876543210"),
    ],
)
def test_normalizes_indian_mobile(raw: str, expected: str) -> None:
    assert normalize_indian_mobile(raw) == expected


@pytest.mark.parametrize("raw", ["1234567890", "987654321", "+1 9876543210", "91 9876543210"])
def test_rejects_invalid_indian_mobile(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_indian_mobile(raw)


def test_registers_farmer_with_canonical_mobile_and_returns_serialized_id() -> None:
    database = FakeDatabase()
    payload = FarmerCreate(
        name="  Ramesh Patel ",
        mobile="+91 98765 43210",
        village="  Rau ",
        district="Indore",
    )

    farmer = asyncio.run(register_farmer(database, payload))

    assert farmer["mobile"] == "9876543210"
    assert farmer["name"] == "Ramesh Patel"
    assert farmer["village"] == "Rau"
    assert isinstance(farmer["id"], str)
    assert "_id" not in farmer
    assert isinstance(farmer["created_at"], datetime)


def test_duplicate_farmer_mobile_is_a_conflict() -> None:
    database = FakeDatabase()
    payload = FarmerCreate(
        name="Ramesh Patel", mobile="9876543210", village="Rau", district="Indore"
    )
    asyncio.run(register_farmer(database, payload))

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            register_farmer(
                database,
                FarmerCreate(
                    name="Another Farmer",
                    mobile="+91 98765 43210",
                    village="Rau",
                    district="Indore",
                ),
            )
        )

    assert error.value.status_code == 409
    assert error.value.detail["code"] == "MOBILE_ALREADY_REGISTERED"


def test_farmer_lookup_normalizes_mobile_input() -> None:
    database = FakeDatabase()
    asyncio.run(
        register_farmer(
            database,
            FarmerCreate(name="Ramesh", mobile="9876543210", village="Rau", district="Indore"),
        )
    )

    farmer = asyncio.run(find_farmer_by_mobile(database, "+91 98765 43210"))

    assert farmer is not None
    assert farmer["mobile"] == "9876543210"


def test_farmer_profile_update_changes_only_editable_fields() -> None:
    database = FakeDatabase()
    registered = asyncio.run(
        register_farmer(
            database,
            FarmerCreate(
                name="Ramesh",
                mobile="9876543210",
                village="Rau",
                district="Indore",
            ),
        )
    )

    updated = asyncio.run(
        update_farmer_profile(
            database,
            registered["id"],
            FarmerUpdate(
                name="Ramesh Patel",
                email="RAMESH@example.com",
                state="Madhya Pradesh",
                preferred_language="hindi",
            ),
        )
    )

    assert updated["name"] == "Ramesh Patel"
    assert updated["email"] == "ramesh@example.com"
    assert updated["state"] == "Madhya Pradesh"
    assert updated["preferred_language"] == "hindi"
    assert updated["mobile"] == "9876543210"


def test_staff_password_hash_and_jwt_round_trip(monkeypatch) -> None:
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: Settings(_env_file=None, jwt_secret=SecretStr("j" * 40)),
    )
    password_hash = hash_password("demo-secret")
    assert verify_password("demo-secret", password_hash)
    assert not verify_password("wrong-secret", password_hash)

    token = create_access_token(str(ObjectId()), "staff")
    assert token
