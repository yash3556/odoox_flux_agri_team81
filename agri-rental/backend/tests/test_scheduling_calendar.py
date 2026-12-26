import asyncio
from datetime import datetime, timezone

from app.modules.scheduling.calendar_service import (
    get_day_calendar,
    get_week_calendar,
)
from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.schemas import ReservationCreate
from scheduling_test_utils import (
    SchedulingDatabase,
    add_booking,
    add_resources,
    reservation_payload,
)


def test_day_and_week_calendars_show_machine_and_operator_free_windows() -> None:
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
    asyncio.run(create_reservation(database, payload))

    day = asyncio.run(get_day_calendar(database, datetime(2027, 6, 10).date()))
    week = asyncio.run(get_week_calendar(database, datetime(2027, 6, 10).date()))
    tractor = next(item for item in day["machines"] if item["code"] == "TR-01")
    operator = day["operators"][0]

    assert len(tractor["reservations"]) == 1
    assert len(tractor["available_windows"]) == 2
    assert len(operator["reservations"]) == 1
    assert len(operator["available_windows"]) == 2
    assert week["week_start"].isoformat() == "2027-06-07"
    assert len(week["days"]) == 7
