from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from pymongo.asynchronous.database import AsyncDatabase

from app.modules.scheduling.reservation_state import get_schedule_state

LOCAL_ZONE = ZoneInfo("Asia/Kolkata")
RAIN_THRESHOLD_MM = 100.0


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, LOCAL_ZONE)
    return start, start + timedelta(days=1)


def _subtract_windows(
    windows: list[tuple[datetime, datetime]],
    busy: list[tuple[datetime, datetime]],
) -> list[dict]:
    available = []
    ordered_busy = sorted(busy)
    for window_start, window_end in windows:
        cursor = window_start
        for busy_start, busy_end in ordered_busy:
            if busy_end <= cursor or busy_start >= window_end:
                continue
            clipped_start = max(busy_start, window_start)
            clipped_end = min(busy_end, window_end)
            if clipped_start > cursor:
                available.append({"starts_at": cursor, "ends_at": clipped_start})
            cursor = max(cursor, clipped_end)
            if cursor >= window_end:
                break
        if cursor < window_end:
            available.append({"starts_at": cursor, "ends_at": window_end})
    return available


def _reservation_flags(reservation: dict, rainfall_by_key: dict) -> list[dict]:
    day = reservation["starts_at"].astimezone(LOCAL_ZONE).date().isoformat()
    village_key = " ".join(reservation["village"].split()).casefold()
    key = (village_key, day)
    flags = {
        item["rainfall_key"]: item
        for item in reservation.get("rainfall_flags", [])
        if item.get("staff_rescheduled")
    }
    reading = rainfall_by_key.get(key)
    if reading and reading["rainfall_mm"] >= RAIN_THRESHOLD_MM:
        flags[reading["id"]] = {
            "rainfall_key": reading["id"],
            "village": reading["village"],
            "day": reading["day"],
            "rainfall_mm": reading["rainfall_mm"],
            "threshold_mm": RAIN_THRESHOLD_MM,
            "staff_rescheduled": False,
        }
    return list(flags.values())


async def _build_calendar(
    day: date,
    machines: list[dict],
    operators: list[dict],
    leaves: list[dict],
    reservations: list[dict],
    rainfall_by_key: dict,
) -> dict:
    start, end = _day_bounds(day)
    day_reservations = [
        item
        for item in reservations
        if item.get("status") == "scheduled"
        and item["starts_at"].astimezone(LOCAL_ZONE).date() == day
    ]

    def calendar_block(item: dict) -> dict:
        return {
            "id": str(item["_id"]),
            "booking_request_id": str(item["booking_request_id"]),
            "rental_type": item["rental_type"],
            "village": item["village"],
            "starts_at": item["starts_at"],
            "ends_at": item["ends_at"],
            "rainfall_flags": _reservation_flags(item, rainfall_by_key),
        }

    machine_views = []
    for machine in machines:
        assigned = [item for item in day_reservations if machine["_id"] in item["machine_ids"]]
        busy = [(item["starts_at"], item["ends_at"]) for item in assigned]
        m_status = machine.get("availability_status", "available")
        unavailable_reason = None
        if m_status in {"maintenance", "breakdown", "inactive"}:
            windows = []
            unavailable_reason = f"Machine is in {m_status} status"
        else:
            windows = _subtract_windows([(start, end)], busy)
            if not windows:
                unavailable_reason = "Fully booked for the day"
        machine_views.append(
            {
                "id": str(machine["_id"]),
                "code": machine["code"],
                "name": machine["name"],
                "machine_type": machine["machine_type"],
                "availability_status": m_status,
                "unavailable_reason": unavailable_reason,
                "available_windows": windows,
                "reservations": [calendar_block(item) for item in assigned],
            }
        )

    operator_views = []
    day_leaves = [
        item
        for item in leaves
        if item["starts_at"] < end.astimezone(timezone.utc)
        and item["ends_at"] > start.astimezone(timezone.utc)
    ]
    for operator in operators:
        assigned = [item for item in day_reservations if item["operator_id"] == operator["_id"]]
        shifts = [
            (
                datetime.combine(day, time.fromisoformat(item["starts_at"]), LOCAL_ZONE),
                datetime.combine(day, time.fromisoformat(item["ends_at"]), LOCAL_ZONE),
            )
            for item in operator.get("shifts", [])
            if item["weekday"] == day.weekday()
        ]
        op_leaves = [item for item in day_leaves if item["operator_id"] == operator["_id"]]
        blocked = [(item["starts_at"], item["ends_at"]) for item in assigned]
        blocked.extend((max(item["starts_at"], start), min(item["ends_at"], end)) for item in op_leaves)
        free_windows = _subtract_windows(shifts, blocked)
        unavailable_reason = None
        if not free_windows:
            if not shifts:
                unavailable_reason = f"No shift configured for {day.strftime('%A')}"
            elif op_leaves:
                lv = op_leaves[0]
                ls = lv["starts_at"].astimezone(LOCAL_ZONE).strftime("%d %b %H:%M")
                le = lv["ends_at"].astimezone(LOCAL_ZONE).strftime("%d %b %H:%M")
                unavailable_reason = f"On leave ({ls} – {le} IST)" + (f" · {lv['reason']}" if lv.get("reason") else "")
            elif assigned:
                unavailable_reason = "Fully booked with existing reservations"
        operator_views.append(
            {
                "id": str(operator["_id"]),
                "employee_code": operator["employee_code"],
                "name": operator["name"],
                "unavailable_reason": unavailable_reason,
                "available_windows": free_windows,
                "reservations": [calendar_block(item) for item in assigned],
                "leaves": [
                    {
                        "id": str(lv["_id"]),
                        "starts_at": lv["starts_at"].astimezone(LOCAL_ZONE).isoformat(),
                        "ends_at": lv["ends_at"].astimezone(LOCAL_ZONE).isoformat(),
                        "reason": lv.get("reason"),
                    }
                    for lv in op_leaves
                ],
            }
        )
    return {"day": day, "machines": machine_views, "operators": operator_views}


async def _calendar_inputs(database: AsyncDatabase, start: date, end: date) -> tuple:
    state = await get_schedule_state(database)
    machines = await database.machines.find({"is_active": True}).to_list(length=500)
    operators = await database.operators.find({"is_active": True}).to_list(length=500)
    start_at, _ = _day_bounds(start)
    _, end_at = _day_bounds(end)
    leaves = await database.operator_leaves.find(
        {
            "starts_at": {"$lt": end_at.astimezone(timezone.utc)},
            "ends_at": {"$gt": start_at.astimezone(timezone.utc)},
        }
    ).to_list(length=5000)
    readings = await database.rainfall_records.find(
        {"day": {"$gte": start.isoformat(), "$lte": end.isoformat()}}
    ).to_list(length=5000)
    rainfall_by_key = {
        (item["village_key"], item["day"]): {
            "id": str(item["_id"]),
            "village": item["village"],
            "day": item["day"],
            "rainfall_mm": item["rainfall_mm"],
        }
        for item in readings
    }
    return machines, operators, leaves, state["reservations"], rainfall_by_key


async def get_day_calendar(database: AsyncDatabase, day: date) -> dict:
    inputs = await _calendar_inputs(database, day, day)
    return await _build_calendar(day, *inputs)


async def get_week_calendar(database: AsyncDatabase, week_of: date) -> dict:
    week_start = week_of - timedelta(days=week_of.weekday())
    week_end = week_start + timedelta(days=6)
    inputs = await _calendar_inputs(database, week_start, week_end)
    days = [
        await _build_calendar(week_start + timedelta(days=offset), *inputs)
        for offset in range(7)
    ]
    return {"week_start": week_start, "days": days}
