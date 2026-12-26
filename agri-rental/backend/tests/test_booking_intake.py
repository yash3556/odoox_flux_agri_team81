import asyncio
from datetime import date

import pytest
from bson import ObjectId
from fastapi import HTTPException

from app.modules.bookings.schemas import BookingRequestCreate, BookingRequestUpdate
from app.modules.bookings.service import (
    create_booking_request,
    list_booking_requests,
    update_booking_request,
)


class Cursor:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    def sort(self, key: str, direction: int) -> "Cursor":
        self.documents.sort(key=lambda document: document[key], reverse=direction < 0)
        return self

    def skip(self, count: int) -> "Cursor":
        self.documents = self.documents[count:]
        return self

    def limit(self, count: int) -> "Cursor":
        self.documents = self.documents[:count]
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

    async def insert_one(self, document: dict):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    async def replace_one(self, query: dict, document: dict) -> None:
        existing = await self.find_one(query)
        if existing:
            existing.clear()
            existing.update(document)

    def find(self, query: dict) -> Cursor:
        return Cursor(
            [
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ]
        )


class FakeDatabase:
    def __init__(self) -> None:
        self.farmers = Collection()
        self.fields = Collection()
        self.booking_requests = Collection()
        self.notification_outbox = Collection()


def test_incomplete_missed_call_is_persisted_as_needs_information() -> None:
    database = FakeDatabase()

    request = asyncio.run(
        create_booking_request(database, BookingRequestCreate(source="missed_call"))
    )

    assert request["status"] == "needs_information"
    assert request["missing_information"] == [
        "farmer_or_contact_mobile",
        "village",
        "rental_type",
        "requested_date",
    ]
    assert request["source"] == "missed_call"
    assert request["id"]
    assert len(database.booking_requests.documents) == 1


def test_contact_mobile_links_returning_farmer_and_prefills_profile() -> None:
    database = FakeDatabase()
    farmer_id = ObjectId()
    database.farmers.documents.append(
        {
            "_id": farmer_id,
            "name": "Ramesh Patel",
            "mobile": "9876543210",
            "village": "Rau",
            "district": "Indore",
        }
    )

    request = asyncio.run(
        create_booking_request(
            database,
            BookingRequestCreate(
                source="call",
                contact_mobile="+91 98765 43210",
                rental_type="tractor_rotavator",
                requested_date=date(2027, 6, 10),
            ),
        )
    )

    assert request["farmer_id"] == str(farmer_id)
    assert request["contact_name"] == "Ramesh Patel"
    assert request["village"] == "Rau"
    assert request["district"] == "Indore"
    assert request["status"] == "received"
    assert database.booking_requests.documents[0]["requested_date"] == "2027-06-10"


@pytest.mark.parametrize(
    ("provided_crop", "expected_crop"),
    [("wheat", "wheat"), (None, "soybean")],
)
def test_booking_keeps_provided_crop_or_uses_field_crop(
    provided_crop: str | None, expected_crop: str
) -> None:
    database = FakeDatabase()
    farmer_id = ObjectId()
    field_id = ObjectId()
    database.farmers.documents.append(
        {
            "_id": farmer_id,
            "name": "Ramesh Patel",
            "mobile": "9876543210",
            "village": "Rau",
            "district": "Indore",
        }
    )
    database.fields.documents.append(
        {"_id": field_id, "farmer_id": farmer_id, "crop": "soybean"}
    )

    request = asyncio.run(
        create_booking_request(
            database,
            BookingRequestCreate(
                source="call",
                farmer_id=str(farmer_id),
                field_id=str(field_id),
                crop=provided_crop,
                rental_type="seed_drill",
                requested_date=date(2027, 6, 10),
            ),
        )
    )

    assert request["crop"] == expected_crop
    notification = database.notification_outbox.documents[-1]
    assert "सीड ड्रिल" in notification["message"]
    assert "10/06/2027" in notification["message"]


def test_group_request_is_saved_without_confirming_machine_or_booking() -> None:
    database = FakeDatabase()

    request = asyncio.run(
        create_booking_request(
            database,
            BookingRequestCreate(
                source="sarpanch_group",
                contact_name="Village Sarpanch",
                village="Rau",
                group_name="Rau Soybean Farmers",
                group_size=20,
            ),
        )
    )

    assert request["source"] == "sarpanch_group"
    assert request["group_size"] == 20
    assert request["status"] == "needs_information"
    assert "confirmed" not in request["status"]


def test_family_request_can_link_to_sarpanch_group_request() -> None:
    database = FakeDatabase()
    group = asyncio.run(
        create_booking_request(
            database,
            BookingRequestCreate(
                source="sarpanch_group",
                contact_name="Sarpanch",
                village="Rau",
                group_name="Rau Farmers",
                group_size=20,
            ),
        )
    )

    member = asyncio.run(
        create_booking_request(
            database,
            BookingRequestCreate(
                source="call",
                group_booking_id=group["group_booking_id"],
                contact_name="Farmer One",
                village="Rau",
            ),
        )
    )

    assert group["group_booking_id"] == group["id"]
    assert member["group_booking_id"] == group["id"]


def test_staff_can_complete_an_incomplete_request_without_erasing_source() -> None:
    database = FakeDatabase()
    request = asyncio.run(
        create_booking_request(database, BookingRequestCreate(source="missed_call"))
    )

    updated = asyncio.run(
        update_booking_request(
            database,
            request["id"],
            BookingRequestUpdate(
                contact_mobile="9876543210",
                village="Rau",
                rental_type="seed_drill",
                requested_date=date(2027, 6, 12),
            ),
        )
    )

    assert updated["source"] == "missed_call"
    assert updated["status"] == "received"
    assert updated["missing_information"] == []


def test_invalid_farmer_link_is_rejected_without_saving_request() -> None:
    database = FakeDatabase()

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            create_booking_request(
                database,
                BookingRequestCreate(source="call", farmer_id="not-an-object-id"),
            )
        )

    assert error.value.status_code == 400
    assert not database.booking_requests.documents


def test_request_history_filters_to_farmer() -> None:
    database = FakeDatabase()
    farmer_id = ObjectId()
    database.booking_requests.documents.extend(
        [
            {"_id": ObjectId(), "farmer_id": farmer_id, "created_at": 2},
            {"_id": ObjectId(), "farmer_id": ObjectId(), "created_at": 1},
        ]
    )

    result = asyncio.run(list_booking_requests(database, farmer_id=str(farmer_id)))

    assert len(result) == 1
    assert result[0]["farmer_id"] == str(farmer_id)
