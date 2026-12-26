import asyncio
from copy import deepcopy
from datetime import datetime, timezone

from bson import ObjectId


class Cursor:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    async def to_list(self, length: int) -> list[dict]:
        return self.documents[:length]

    def sort(self, key, direction: int = 1) -> "Cursor":
        keys = key if isinstance(key, list) else [(key, direction)]
        for field, order in reversed(keys):
            self.documents.sort(
                key=lambda item: item[field], reverse=order < 0
            )
        return self


class Documents:
    def __init__(self, documents: list[dict] | None = None) -> None:
        self.documents = documents or []

    async def find_one(self, query: dict, projection: dict | None = None) -> dict | None:
        for document in self.documents:
            if all(document.get(key) == value for key, value in query.items()):
                return document
        return None

    async def insert_one(self, document: dict):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    def find(self, query: dict) -> Cursor:
        result = []
        for document in self.documents:
            matches = True
            for key, value in query.items():
                if isinstance(value, dict):
                    actual = document.get(key)
                    matches = all(
                        (actual in expected if operator == "$in" else
                         actual >= expected if operator == "$gte" else
                         actual <= expected if operator == "$lte" else
                         actual < expected if operator == "$lt" else
                         actual > expected if operator == "$gt" else False)
                        for operator, expected in value.items()
                    )
                else:
                    matches = document.get(key) == value
                if not matches:
                    break
            if matches:
                result.append(document)
        return Cursor(result)

    async def update_one(self, query: dict, update: dict, upsert: bool = False):
        document = await self.find_one(query)
        if document is None and upsert:
            document = {"_id": query["_id"]}
            document.update(update.get("$setOnInsert", {}))
            self.documents.append(document)
        if document is not None:
            document.update(update.get("$set", {}))
            for key, value in update.get("$push", {}).items():
                document.setdefault(key, []).append(value)
        return type("UpdateResult", (), {"matched_count": int(document is not None)})()


class AtomicScheduleState:
    def __init__(self) -> None:
        self.document: dict | None = None
        self.lock = asyncio.Lock()

    async def update_one(self, query: dict, update: dict, upsert: bool = False):
        if self.document is None and upsert:
            self.document = {"_id": query["_id"], **update["$setOnInsert"]}

    async def find_one(self, query: dict) -> dict | None:
        if self.document and self.document["_id"] == query["_id"]:
            return deepcopy(self.document)
        return None

    async def find_one_and_update(
        self, query: dict, update: dict, return_document=None
    ) -> dict | None:
        async with self.lock:
            if self.document is None or self.document["version"] != query["version"]:
                return None
            self.document["reservations"] = deepcopy(update["$set"]["reservations"])
            self.document["version"] += update["$inc"]["version"]
            return deepcopy(self.document)


class Leaves:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def find_one(self, query: dict) -> dict | None:
        for leave in self.documents:
            if leave["operator_id"] != query["operator_id"]:
                continue
            if leave["starts_at"] < query["starts_at"]["$lt"] and leave["ends_at"] > query["ends_at"]["$gt"]:
                return leave
        return None

    def find(self, query: dict) -> Cursor:
        return Cursor(
            [
                item
                for item in self.documents
                if item["starts_at"] < query["starts_at"]["$lt"]
                and item["ends_at"] > query["ends_at"]["$gt"]
            ]
        )


class TravelTimes:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def find_one(self, query: dict) -> dict | None:
        return next(
            (
                item for item in self.documents
                if item["from_key"] == query["from_key"]
                and item["to_key"] == query["to_key"]
            ),
            None,
        )


class RainfallRecords(Documents):
    async def update_one(self, query: dict, update: dict, upsert: bool = False):
        document = await self.find_one(query)
        inserted = document is None and upsert
        if inserted:
            document = {"_id": ObjectId(), **update.get("$setOnInsert", {})}
            self.documents.append(document)
        if document is not None:
            document.update(update.get("$set", {}))
            for key, value in update.get("$push", {}).items():
                document.setdefault(key, []).append(value)
        return type("UpdateResult", (), {"matched_count": int(document is not None)})()


class Outbox(Documents):
    async def insert_one(self, document: dict):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()


class SchedulingDatabase:
    def __init__(self) -> None:
        self.booking_requests = Documents()
        self.machines = Documents()
        self.operators = Documents()
        self.operator_leaves = Leaves()
        self.village_travel_times = TravelTimes()
        self.schedule_state = AtomicScheduleState()
        self.rainfall_records = RainfallRecords()
        self.notification_outbox = Outbox()
        self.jobs = Documents()
        self.bills = Documents()
        self.fuel_refills = Documents()
        self.farmers = Documents()


def add_booking(
    database: SchedulingDatabase,
    created_at: datetime,
    *,
    village: str = "Rau",
    rental_type: str = "seed_drill",
    group_booking_id: ObjectId | None = None,
    farmer_id: ObjectId | None = None,
) -> ObjectId:
    identifier = ObjectId()
    database.booking_requests.documents.append(
        {
            "_id": identifier,
            "source": "call",
            "farmer_id": farmer_id,
            "field_id": None,
            "group_booking_id": group_booking_id,
            "contact_name": "Farmer",
            "contact_mobile": "9876543210",
            "village": village,
            "district": "Indore",
            "rental_type": rental_type,
            "requested_date": "2027-06-10",
            "reported_area_value": 1.0,
            "reported_area_unit": "acre",
            "crop": "soybean",
            "group_name": None,
            "group_size": None,
            "agreed_rate_paise": None,
            "agreed_rate_basis": None,
            "notes": None,
            "status": "received",
            "missing_information": [],
            "created_at": created_at,
            "updated_at": created_at,
        }
    )
    return identifier


def add_resources(database: SchedulingDatabase) -> dict[str, ObjectId]:
    ids = {
        "tractor": ObjectId(),
        "seed_drill": ObjectId(),
        "operator": ObjectId(),
    }
    database.machines.documents.extend(
        [
            {
                "_id": ids["tractor"],
                "code": "TR-01",
                "name": "Tractor",
                "machine_type": "tractor",
                "is_active": True,
            },
            {
                "_id": ids["seed_drill"],
                "code": "SD-01",
                "name": "Seed drill",
                "machine_type": "seed_drill",
                "is_active": True,
            },
        ]
    )
    database.operators.documents.append(
        {
            "_id": ids["operator"],
            "employee_code": "OP-01",
            "name": "Operator One",
            "is_active": True,
            "shifts": [
                {"weekday": 3, "starts_at": "06:00:00", "ends_at": "18:00:00"}
            ],
        }
    )
    return ids


def reservation_payload(
    booking_id: ObjectId,
    resources: dict[str, ObjectId],
    starts_at: str,
    ends_at: str,
) -> dict:
    return {
        "booking_request_id": str(booking_id),
        "machine_ids": [str(resources["tractor"]), str(resources["seed_drill"])],
        "operator_id": str(resources["operator"]),
        "starts_at": starts_at,
        "ends_at": ends_at,
    }


def utc_date_time(hour: int, minute: int = 0) -> str:
    return datetime(2027, 6, 10, hour, minute, tzinfo=timezone.utc).isoformat()
