import asyncio
from datetime import date, datetime, timezone

from bson import ObjectId
from bson.decimal128 import Decimal128

from app.modules.farmers.schemas import FarmerRecognition
from app.modules.farmers.service import recognize_farmer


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
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    async def find_one(self, query: dict, projection: dict | None = None) -> dict | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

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
        farmer_id = ObjectId()
        now = datetime.now(timezone.utc)
        self.farmers = Collection(
            [
                {
                    "_id": farmer_id,
                    "name": "Ramesh Patel",
                    "mobile": "9876543210",
                    "village": "Rau",
                    "district": "Indore",
                    "created_at": now,
                }
            ]
        )
        self.fields = Collection(
            [
                {
                    "_id": ObjectId(),
                    "farmer_id": farmer_id,
                    "name": "North Field",
                    "village": "Rau",
                    "district": "Indore",
                    "area_value": Decimal128("12"),
                    "area_unit": "bigha",
                    "conversion_acres_per_unit": Decimal128("0.4"),
                    "area_acres": Decimal128("4.8"),
                    "crop": "soybean",
                    "created_at": now,
                }
            ]
        )
        self.booking_requests = Collection(
            [
                {
                    "_id": ObjectId(),
                    "source": "call",
                    "farmer_id": farmer_id,
                    "field_id": None,
                    "group_booking_id": None,
                    "contact_name": "Ramesh Patel",
                    "contact_mobile": "9876543210",
                    "village": "Rau",
                    "district": "Indore",
                    "rental_type": "tractor_rotavator",
                    "requested_date": date(2027, 6, 10),
                    "reported_area_value": 12,
                    "reported_area_unit": "bigha",
                    "crop": "soybean",
                    "group_name": None,
                    "group_size": None,
                    "notes": None,
                    "status": "received",
                    "missing_information": [],
                    "created_at": now,
                    "updated_at": now,
                }
            ]
        )


def test_mobile_lookup_returns_profile_fields_and_past_requests() -> None:
    result = asyncio.run(recognize_farmer(FakeDatabase(), "+91 98765 43210"))
    assert result is not None
    response = FarmerRecognition.model_validate(result)

    assert response.farmer.name == "Ramesh Patel"
    assert response.fields[0].area_acres == 4.8
    assert response.past_requests[0].rental_type == "tractor_rotavator"
