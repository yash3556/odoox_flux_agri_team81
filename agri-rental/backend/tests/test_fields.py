import asyncio
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from bson import ObjectId
from bson.decimal128 import Decimal128
from fastapi import HTTPException

from app.modules.fields.schemas import (
    DistrictConversionUpdate,
    FieldCreate,
    FieldUpdate,
)
from app.modules.fields.service import (
    create_field,
    set_district_conversion,
)
from app.modules.fields.field_management import (
    delete_farmer_field,
    update_farmer_field,
)


class Cursor:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    def sort(self, key: str, direction: int) -> "Cursor":
        self.documents.sort(key=lambda document: document[key], reverse=direction < 0)
        return self

    async def to_list(self, length: int) -> list[dict]:
        return self.documents[:length]


class Collection:
    def __init__(self, documents: list[dict] | None = None) -> None:
        self.documents = documents or []

    async def find_one(self, query: dict, projection: dict | None = None) -> dict | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

    async def update_one(self, query: dict, update: dict, upsert: bool = False) -> None:
        document = await self.find_one(query)
        if document is None and upsert:
            self.documents.append(dict(update["$set"]))
        elif document is not None:
            document.update(update["$set"])
        return type("UpdateResult", (), {"matched_count": 1 if document else 0})()

    async def insert_one(self, document: dict):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    async def delete_one(self, query: dict) -> None:
        document = await self.find_one(query)
        if document is not None:
            self.documents.remove(document)

    def find(self, query: dict) -> Cursor:
        matches = [
            document
            for document in self.documents
            if all(document.get(key) == value for key, value in query.items())
        ]
        return Cursor(matches)


class FakeDatabase:
    def __init__(self, district: str = "Indore") -> None:
        self.farmer_id = ObjectId()
        self.farmers = Collection(
            [
                {
                    "_id": self.farmer_id,
                    "name": "Ramesh",
                    "village": "Rau",
                    "district": district,
                }
            ]
        )
        self.fields = Collection()
        self.district_conversions = Collection()
        self.booking_requests = Collection()


def test_bigha_field_uses_configured_district_conversion_and_keeps_source_value() -> None:
    database = FakeDatabase()
    asyncio.run(
        set_district_conversion(
            database,
            "Indore",
            DistrictConversionUpdate(bigha_acres=0.4, source_note="Verified district setting"),
            str(ObjectId()),
        )
    )

    field = asyncio.run(
        create_field(
            database,
            str(database.farmer_id),
            FieldCreate(name="North field", area_value=12.5, area_unit="bigha", crop="soybean"),
        )
    )

    assert field["area_value"] == 12.5
    assert field["area_unit"] == "bigha"
    assert field["conversion_acres_per_unit"] == 0.4
    assert field["area_acres"] == 5.0
    assert field["farmer_id"] == str(database.farmer_id)
    saved = database.fields.documents[0]
    assert saved["area_acres"] == Decimal128("5.00")


def test_bigha_field_is_not_saved_without_district_conversion() -> None:
    database = FakeDatabase()

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            create_field(
                database,
                str(database.farmer_id),
                FieldCreate(name="North field", area_value=12, area_unit="bigha", crop="soybean"),
            )
        )

    assert error.value.status_code == 422
    assert error.value.detail["code"] == "BIGHA_CONVERSION_NOT_CONFIGURED"
    assert not database.fields.documents


def test_acre_field_has_identity_conversion_factor() -> None:
    database = FakeDatabase()

    field = asyncio.run(
        create_field(
            database,
            str(database.farmer_id),
            FieldCreate(name="South field", area_value=2.75, area_unit="acre", crop="wheat"),
        )
    )

    assert field["conversion_acres_per_unit"] == 1
    assert field["area_acres"] == 2.75


def test_farmer_can_have_multiple_saved_fields() -> None:
    database = FakeDatabase()
    first = asyncio.run(
        create_field(
            database,
            str(database.farmer_id),
            FieldCreate(name="North", area_value=2, area_unit="acre", crop="soybean"),
        )
    )
    second = asyncio.run(
        create_field(
            database,
            str(database.farmer_id),
            FieldCreate(name="South", area_value=3, area_unit="acre", crop="wheat"),
        )
    )

    assert first["id"] != second["id"]
    assert len(database.fields.documents) == 2


def test_farmer_can_update_field_and_recalculate_acres() -> None:
    database = FakeDatabase()
    field = asyncio.run(
        create_field(
            database,
            str(database.farmer_id),
            FieldCreate(
                name="North",
                area_value=2,
                area_unit="acre",
                crop="soybean",
            ),
        )
    )

    updated = asyncio.run(
        update_farmer_field(
            database,
            str(database.farmer_id),
            field["id"],
            FieldUpdate(name="Renamed field", area_value=3.5, crop="wheat"),
        )
    )

    assert updated["name"] == "Renamed field"
    assert updated["area_value"] == 3.5
    assert updated["area_acres"] == 3.5
    assert updated["crop"] == "wheat"


def test_farmer_can_delete_field_without_booking_history() -> None:
    database = FakeDatabase()
    field = asyncio.run(
        create_field(
            database,
            str(database.farmer_id),
            FieldCreate(
                name="North",
                area_value=2,
                area_unit="acre",
                crop="soybean",
            ),
        )
    )

    asyncio.run(
        delete_farmer_field(database, str(database.farmer_id), field["id"])
    )

    assert not database.fields.documents
