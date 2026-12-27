import asyncio
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId

from app.modules.scheduling.availability_preview import (
    build_availability_preview,
    list_eligible_bookings,
)
from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.schemas import ReservationCreate
from scheduling_test_utils import SchedulingDatabase, add_booking, add_resources

IST = ZoneInfo("Asia/Kolkata")


def test_eligible_bookings_excludes_reserved_and_cancelled():
    db = SchedulingDatabase()
    resources = add_resources(db)
    now = datetime.now(timezone.utc)
    ready_id = add_booking(db, now, village="Sanwer", rental_type="tractor_rotavator")
    cancelled_id = add_booking(db, now, village="Sanwer", rental_type="tractor_rotavator")
    db.booking_requests.documents[-1]["status"] = "cancelled"
    reserved_id = add_booking(db, now, village="Sanwer", rental_type="tractor_rotavator")
    db.schedule_state.document = {
        "_id": "dharti-resource-schedule",
        "version": 1,
        "reservations": [{
            "_id": ObjectId(),
            "booking_request_id": reserved_id,
            "machine_ids": [resources["tractor"]],
            "operator_id": resources["operator"],
            "village": "Sanwer",
            "rental_type": "tractor_rotavator",
            "starts_at": datetime(2027, 6, 10, 8, 0, tzinfo=IST).astimezone(timezone.utc),
            "ends_at": datetime(2027, 6, 10, 10, 0, tzinfo=IST).astimezone(timezone.utc),
            "status": "scheduled",
        }],
    }

    result = asyncio.run(list_eligible_bookings(db))
    ids = [item["id"] for item in result]
    assert str(ready_id) in ids
    assert str(cancelled_id) not in ids
    assert str(reserved_id) not in ids


def test_preview_sorts_operators_and_filters_incompatible_machines():
    db = SchedulingDatabase()
    resources = add_resources(db)
    req_id = add_booking(db, datetime.now(timezone.utc), village="Sanwer", rental_type="tractor_rotavator")
    leave_op_id = ObjectId()
    db.operators.documents.append({
        "_id": leave_op_id,
        "employee_code": "OP-00",
        "name": "On Leave Op",
        "is_active": True,
        "shifts": [{"weekday": d, "starts_at": "06:00:00", "ends_at": "20:00:00"} for d in range(7)],
    })
    db.operator_leaves.documents.append({
        "_id": ObjectId(),
        "operator_id": leave_op_id,
        "starts_at": datetime(2027, 6, 10, 6, 0, tzinfo=IST).astimezone(timezone.utc),
        "ends_at": datetime(2027, 6, 10, 18, 0, tzinfo=IST).astimezone(timezone.utc),
        "reason": "Personal",
    })

    preview = asyncio.run(build_availability_preview(
        db,
        str(req_id),
        datetime(2027, 6, 10, 8, 0, tzinfo=IST),
        datetime(2027, 6, 10, 10, 0, tzinfo=IST),
        [str(resources["tractor"])],
        str(resources["operator"]),
    ))
    assert preview["operators"][0]["available"] is True
    assert preview["operators"][-1]["id"] == str(leave_op_id)
    assert preview["operators"][-1]["reason_code"] == "OPERATOR_ON_LEAVE"

    seed_drill = next(m for m in preview["machines"] if m["machine_type"] == "seed_drill")
    assert seed_drill["compatible"] is False
    assert seed_drill["available"] is False
    assert seed_drill["reason_code"] == "MACHINE_COMBINATION_INVALID"
    assert preview["can_create"] is True


def test_overnight_shift_allows_midnight_crossing_reservation():
    db = SchedulingDatabase()
    resources = add_resources(db)
    db.operators.documents[0]["shifts"] = [
        {"weekday": d, "starts_at": "20:00:00", "ends_at": "06:00:00"} for d in range(7)
    ]
    req_id = add_booking(db, datetime.now(timezone.utc), village="Sanwer", rental_type="tractor_rotavator")
    payload = ReservationCreate(
        booking_request_id=str(req_id),
        machine_ids=[str(resources["tractor"])],
        operator_id=str(resources["operator"]),
        starts_at=datetime(2027, 6, 10, 22, 0, tzinfo=IST),
        ends_at=datetime(2027, 6, 11, 2, 0, tzinfo=IST),
    )
    created = asyncio.run(create_reservation(db, payload))
    assert created["status"] == "scheduled"
