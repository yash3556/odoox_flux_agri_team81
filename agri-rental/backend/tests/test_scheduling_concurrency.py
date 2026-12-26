import asyncio
from datetime import datetime, timezone

from fastapi import HTTPException

from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.schemas import ReservationCreate
from scheduling_test_utils import (
    SchedulingDatabase,
    add_booking,
    add_resources,
    reservation_payload,
)


def test_competing_duplicate_submissions_create_exactly_one_reservation() -> None:
    database = SchedulingDatabase()
    resources = add_resources(database)
    request_id = add_booking(database, datetime.now(timezone.utc))
    payload = ReservationCreate(
        **reservation_payload(
            request_id,
            resources,
            "2027-06-10T07:00:00+05:30",
            "2027-06-10T08:00:00+05:30",
        )
    )

    async def compete():
        return await asyncio.gather(
            create_reservation(database, payload),
            create_reservation(database, payload),
            return_exceptions=True,
        )

    results = asyncio.run(compete())
    successes = [result for result in results if isinstance(result, dict)]
    failures = [result for result in results if isinstance(result, HTTPException)]

    assert len(successes) == 1
    assert len(failures) == 1
    assert failures[0].status_code == 409
    assert len(database.schedule_state.document["reservations"]) == 1
