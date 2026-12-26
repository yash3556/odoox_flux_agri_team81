import asyncio
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId

from app.modules.scheduling.calendar_service import get_day_calendar
from app.modules.operators.service import delete_operator_leave
from scheduling_test_utils import SchedulingDatabase

IST = ZoneInfo("Asia/Kolkata")


def test_maintenance_machine_and_leave_reasons_and_partial_day() -> None:
    db = SchedulingDatabase()
    m_avail = ObjectId()
    m_maint = ObjectId()
    op_leave = ObjectId()
    op_partial = ObjectId()
    db.machines.documents.extend([
        {"_id": m_avail, "code": "T1", "name": "Tractor", "machine_type": "tractor", "is_active": True, "availability_status": "available"},
        {"_id": m_maint, "code": "T2", "name": "Broken", "machine_type": "tractor", "is_active": True, "availability_status": "maintenance"},
    ])
    shifts = [{"weekday": d, "starts_at": "06:00", "ends_at": "20:00"} for d in range(7)]
    db.operators.documents.extend([
        {"_id": op_leave, "employee_code": "OP-A", "name": "On Leave", "is_active": True, "shifts": shifts},
        {"_id": op_partial, "employee_code": "OP-B", "name": "Partial", "is_active": True, "shifts": shifts},
    ])
    db.operator_leaves.documents.extend([
        {
            "_id": ObjectId(), "operator_id": op_leave,
            "starts_at": datetime(2026, 12, 22, 17, 49, tzinfo=timezone.utc),
            "ends_at": datetime(2026, 12, 30, 17, 49, tzinfo=timezone.utc),
            "reason": "Personal",
        },
        {
            "_id": ObjectId(), "operator_id": op_partial,
            "starts_at": datetime(2026, 12, 26, 10, 0, tzinfo=IST).astimezone(timezone.utc),
            "ends_at": datetime(2026, 12, 26, 14, 0, tzinfo=IST).astimezone(timezone.utc),
            "reason": "Medical",
        },
    ])

    cal = asyncio.run(get_day_calendar(db, date(2026, 12, 26)))
    machines = {m["code"]: m for m in cal["machines"]}
    ops = {o["employee_code"]: o for o in cal["operators"]}

    assert len(machines["T1"]["available_windows"]) == 1
    assert machines["T2"]["available_windows"] == []
    assert "maintenance" in machines["T2"]["unavailable_reason"]

    # OP-A is on full-day leave on 26 Dec -> clear reason returned
    assert ops["OP-A"]["available_windows"] == []
    assert "On leave" in ops["OP-A"]["unavailable_reason"]
    assert "Personal" in ops["OP-A"]["unavailable_reason"]

    # OP-B has partial-day leave 10:00–14:00 IST -> 06:00–10:00 and 14:00–20:00 remain free!
    assert len(ops["OP-B"]["available_windows"]) == 2
    assert ops["OP-B"]["available_windows"][0]["ends_at"].astimezone(IST).hour == 10
    assert ops["OP-B"]["available_windows"][1]["starts_at"].astimezone(IST).hour == 14

    # On 31 Dec (after leave expires), OP-A is available 06:00–20:00 IST
    cal_after = asyncio.run(get_day_calendar(db, date(2026, 12, 31)))
    op_a_after = next(o for o in cal_after["operators"] if o["employee_code"] == "OP-A")
    assert len(op_a_after["available_windows"]) == 1
    assert op_a_after["unavailable_reason"] is None
