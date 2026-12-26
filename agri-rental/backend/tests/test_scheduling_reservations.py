import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId
from fastapi import HTTPException

from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.schemas import ReservationCreate
from scheduling_test_utils import (
    SchedulingDatabase,
    add_booking,
    add_resources,
    reservation_payload,
)


def test_seed_drill_reservation_claims_tractor_drill_and_operator_together() -> None:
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

    result = asyncio.run(create_reservation(database, payload))

    assert result["rental_type"] == "seed_drill"
    assert set(result["machine_ids"]) == {
        str(resources["tractor"]),
        str(resources["seed_drill"]),
    }
    assert result["operator_id"] == str(resources["operator"])
    assert result["agreed_rate_paise"] == 90_000
    assert len(database.schedule_state.document["reservations"]) == 1


def test_overlapping_request_fails_without_partial_reservation() -> None:
    database = SchedulingDatabase()
    resources = add_resources(database)
    now = datetime.now(timezone.utc)
    first_id = add_booking(database, now)
    second_id = add_booking(database, now + timedelta(seconds=1))
    first = ReservationCreate(
        **reservation_payload(
            first_id,
            resources,
            "2027-06-10T07:00:00+05:30",
            "2027-06-10T08:00:00+05:30",
        )
    )
    second = ReservationCreate(
        **reservation_payload(
            second_id,
            resources,
            "2027-06-10T07:30:00+05:30",
            "2027-06-10T08:30:00+05:30",
        )
    )
    asyncio.run(create_reservation(database, first))

    with pytest.raises(HTTPException) as error:
        asyncio.run(create_reservation(database, second))
    assert error.value.detail["code"] == "RESOURCE_TIME_CONFLICT"
    assert len(database.schedule_state.document["reservations"]) == 1


def test_group_rate_is_snapshotted_from_parent_request() -> None:
    database = SchedulingDatabase()
    resources = add_resources(database)
    group_id = ObjectId()
    database.booking_requests.documents.append(
        {
            "_id": group_id,
            "source": "sarpanch_group",
            "agreed_rate_paise": 75_000,
            "agreed_rate_basis": "per_acre",
        }
    )
    request_id = add_booking(
        database, datetime.now(timezone.utc), group_booking_id=group_id
    )
    payload = ReservationCreate(
        **reservation_payload(
            request_id,
            resources,
            "2027-06-10T07:00:00+05:30",
            "2027-06-10T08:00:00+05:30",
        )
    )

    result = asyncio.run(create_reservation(database, payload))

    assert result["agreed_rate_paise"] == 75_000
    assert result["agreed_rate_basis"] == "per_acre"
    assert result["rate_source"] == "group_agreed"


def test_operator_shift_and_leave_are_enforced_before_reserving() -> None:
    database = SchedulingDatabase()
    resources = add_resources(database)
    request_id = add_booking(database, datetime.now(timezone.utc))
    outside_shift = ReservationCreate(
        **reservation_payload(
            request_id,
            resources,
            "2027-06-10T05:00:00+05:30",
            "2027-06-10T05:30:00+05:30",
        )
    )
    with pytest.raises(HTTPException) as shift_error:
        asyncio.run(create_reservation(database, outside_shift))
    assert shift_error.value.detail["code"] == "OUTSIDE_OPERATOR_SHIFT"

    database.operator_leaves.documents.append(
        {
            "operator_id": resources["operator"],
            "starts_at": datetime(2027, 6, 10, 1, 30, tzinfo=timezone.utc),
            "ends_at": datetime(2027, 6, 10, 2, 30, tzinfo=timezone.utc),
        }
    )
    on_leave = ReservationCreate(
        **reservation_payload(
            request_id,
            resources,
            "2027-06-10T07:00:00+05:30",
            "2027-06-10T08:00:00+05:30",
        )
    )
    with pytest.raises(HTTPException) as leave_error:
        asyncio.run(create_reservation(database, on_leave))
    assert leave_error.value.detail["code"] == "OPERATOR_ON_LEAVE"
    assert database.schedule_state.document["reservations"] == []
