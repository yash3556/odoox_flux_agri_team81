import asyncio
from datetime import date, datetime, timezone

from bson import ObjectId

from app.modules.scheduling.calendar_service import get_day_calendar
from app.modules.scheduling.rainfall_service import record_daily_rainfall
from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.rescheduling_service import manually_reschedule
from app.modules.scheduling.schemas import (
    ManualRescheduleCreate,
    RainfallUpdate,
    ReservationCreate,
)
from scheduling_test_utils import (
    SchedulingDatabase,
    add_booking,
    add_resources,
    reservation_payload,
)


def _create_seed_job(database: SchedulingDatabase):
    resources = add_resources(database)
    request_id = add_booking(database, datetime.now(timezone.utc))
    reservation = asyncio.run(
        create_reservation(
            database,
            ReservationCreate(
                **reservation_payload(
                    request_id,
                    resources,
                    "2027-06-10T07:00:00+05:30",
                    "2027-06-10T08:00:00+05:30",
                )
            ),
        )
    )
    return resources, request_id, reservation


def test_rainfall_threshold_flags_jobs_and_correction_clears_unhandled_flags() -> None:
    database = SchedulingDatabase()
    _, request_id, reservation = _create_seed_job(database)
    actor_id = str(ObjectId())

    rainfall = asyncio.run(
        record_daily_rainfall(
            database, "Rau", date(2027, 6, 10), RainfallUpdate(rainfall_mm=100), actor_id
        )
    )
    assert rainfall["threshold_reached"] is True
    assert rainfall["affected_reservation_ids"] == [reservation["id"]]
    day = asyncio.run(get_day_calendar(database, date(2027, 6, 10)))
    assert day["machines"][0]["reservations"][0]["rainfall_flags"][0]["rainfall_mm"] == 100
    assert day["machines"][0]["reservations"][0]["booking_request_id"] == str(request_id)

    corrected = asyncio.run(
        record_daily_rainfall(
            database, "Rau", date(2027, 6, 10), RainfallUpdate(rainfall_mm=80), actor_id
        )
    )
    day = asyncio.run(get_day_calendar(database, date(2027, 6, 10)))
    assert corrected["threshold_reached"] is False
    assert corrected["affected_reservation_ids"] == []
    assert day["machines"][0]["reservations"][0]["rainfall_flags"] == []


def test_staff_reschedule_is_manual_notified_and_keeps_its_rain_flag() -> None:
    database = SchedulingDatabase()
    resources, request_id, reservation = _create_seed_job(database)
    actor_id = str(ObjectId())
    asyncio.run(
        record_daily_rainfall(
            database, "Rau", date(2027, 6, 10), RainfallUpdate(rainfall_mm=120), actor_id
        )
    )
    assert database.schedule_state.document["reservations"][0]["starts_at"].hour == 1

    moved = asyncio.run(
        manually_reschedule(
            database,
            reservation["id"],
            ManualRescheduleCreate(
                **reservation_payload(
                    request_id,
                    resources,
                    "2027-06-10T09:00:00+05:30",
                    "2027-06-10T10:00:00+05:30",
                ),
                reason="Rain disruption",
            ),
            actor_id,
        )
    )
    assert moved["starts_at"].hour == 3
    assert moved["rainfall_flags"][0]["staff_rescheduled"] is True
    assert len(database.notification_outbox.documents) == 1
    notification = database.notification_outbox.documents[0]
    assert notification["event_type"] == "booking_rescheduled"
    assert "10/06/2027" in notification["message"]
    assert "09:00" in notification["message"]

    asyncio.run(
        record_daily_rainfall(
            database, "Rau", date(2027, 6, 10), RainfallUpdate(rainfall_mm=50), actor_id
        )
    )
    day = asyncio.run(get_day_calendar(database, date(2027, 6, 10)))
    flagged = day["machines"][0]["reservations"][0]["rainfall_flags"]
    assert flagged[0]["staff_rescheduled"] is True
    assert flagged[0]["rainfall_mm"] == 120
