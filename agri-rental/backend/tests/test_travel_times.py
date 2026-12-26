import asyncio

import pytest
from bson import ObjectId
from fastapi import HTTPException

from app.modules.scheduling.schemas import TravelTimeUpdate, VillagePair
from app.modules.scheduling.travel_service import (
    get_travel_time,
    resolve_travel_minutes,
    set_travel_time,
)


class TravelTimes:
    def __init__(self) -> None:
        self.documents: dict[tuple[str, str], dict] = {}

    async def update_one(self, query: dict, update: dict, upsert: bool) -> None:
        self.documents[(query["from_key"], query["to_key"])] = update["$set"]

    async def find_one(self, query: dict) -> dict | None:
        return self.documents.get((query["from_key"], query["to_key"]))


class FakeDatabase:
    def __init__(self) -> None:
        self.village_travel_times = TravelTimes()


def test_travel_times_are_directed_and_unknown_pair_names_both_villages() -> None:
    database = FakeDatabase()
    asyncio.run(
        set_travel_time(
            database,
            VillagePair(from_village="Rau", to_village="Depalpur"),
            TravelTimeUpdate(travel_minutes=35),
            actor_id=str(ObjectId()),
        )
    )

    assert asyncio.run(resolve_travel_minutes(database, "RAU", "Depalpur")) == 35
    assert asyncio.run(resolve_travel_minutes(database, " Rau ", "rau")) == 0

    with pytest.raises(HTTPException) as error:
        asyncio.run(resolve_travel_minutes(database, "Depalpur", "Rau"))
    assert error.value.status_code == 409
    assert "Depalpur" in error.value.detail["message"]
    assert "Rau" in error.value.detail["message"]


def test_reading_unknown_travel_time_returns_actionable_error() -> None:
    with pytest.raises(HTTPException) as error:
        asyncio.run(
            get_travel_time(
                FakeDatabase(),
                VillagePair(from_village="Rau", to_village="Sanwer"),
            )
        )
    assert error.value.status_code == 404
    assert error.value.detail["from_village"] == "Rau"
    assert error.value.detail["to_village"] == "Sanwer"


def test_same_village_travel_is_implicitly_zero_and_cannot_be_configured() -> None:
    database = FakeDatabase()
    pair = VillagePair(from_village="Rau", to_village=" rau ")
    assert asyncio.run(get_travel_time(database, pair)) == {
        "from_village": "Rau",
        "to_village": "rau",
        "travel_minutes": 0,
        "configured": False,
        "updated_at": None,
    }

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            set_travel_time(
                database, pair, TravelTimeUpdate(travel_minutes=1), str(ObjectId())
            )
        )
    assert error.value.status_code == 422
