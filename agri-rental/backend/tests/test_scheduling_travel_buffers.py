import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.schemas import ReservationCreate
from scheduling_test_utils import (
    SchedulingDatabase,
    add_booking,
    add_resources,
    reservation_payload,
)


def _configure_travel(database: SchedulingDatabase, source: str, target: str, minutes: int) -> None:
    database.village_travel_times.documents.append(
        {
            "from_key": source.casefold(),
            "to_key": target.casefold(),
            "travel_minutes": minutes,
        }
    )


def test_previous_job_travel_buffer_is_checked() -> None:
    database = SchedulingDatabase()
    resources = add_resources(database)
    now = datetime.now(timezone.utc)
    first_id = add_booking(database, now, village="Rau")
    second_id = add_booking(database, now + timedelta(seconds=1), village="Sanwer")
    _configure_travel(database, "Rau", "Sanwer", 45)
    first = ReservationCreate(
        **reservation_payload(first_id, resources, "2027-06-10T07:00:00+05:30", "2027-06-10T07:30:00+05:30")
    )
    second = ReservationCreate(
        **reservation_payload(second_id, resources, "2027-06-10T08:00:00+05:30", "2027-06-10T09:00:00+05:30")
    )
    asyncio.run(create_reservation(database, first))

    with pytest.raises(HTTPException) as error:
        asyncio.run(create_reservation(database, second))
    assert error.value.detail["code"] == "INSUFFICIENT_TRAVEL_BUFFER"


def test_next_job_travel_buffer_is_checked() -> None:
    database = SchedulingDatabase()
    resources = add_resources(database)
    now = datetime.now(timezone.utc)
    first_id = add_booking(database, now, village="Sanwer")
    later_created_id = add_booking(database, now + timedelta(seconds=1), village="Rau")
    _configure_travel(database, "Rau", "Sanwer", 45)
    first = ReservationCreate(
        **reservation_payload(first_id, resources, "2027-06-10T09:00:00+05:30", "2027-06-10T10:00:00+05:30")
    )
    later = ReservationCreate(
        **reservation_payload(later_created_id, resources, "2027-06-10T08:00:00+05:30", "2027-06-10T08:45:00+05:30")
    )
    asyncio.run(create_reservation(database, first))

    with pytest.raises(HTTPException) as error:
        asyncio.run(create_reservation(database, later))
    assert error.value.detail["code"] == "INSUFFICIENT_TRAVEL_BUFFER"
