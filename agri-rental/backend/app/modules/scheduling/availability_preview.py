from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.scheduling.queue_service import list_queue
from app.modules.scheduling.reservation_checks import (
    REQUIRED_MACHINES,
    _check_operator_leave,
    _check_operator_shift,
    _check_resource_travel,
    _get_rate,
    _load_request,
    shift_windows_for_range,
)
from app.modules.scheduling.reservation_state import get_schedule_state
from app.modules.scheduling.travel_service import resolve_travel_minutes

LOCAL_ZONE = ZoneInfo("Asia/Kolkata")


def _shift_summary(operator: dict, start_local: datetime, end_local: datetime) -> str | None:
    windows = shift_windows_for_range(operator, start_local, end_local)
    matching = [
        w for w in windows if w[0].date() == start_local.date() or (w[0] <= start_local < w[1])
    ]
    if not matching:
        return None
    return ", ".join(f"{w[0].strftime('%H:%M')}–{w[1].strftime('%H:%M')}" for w in matching)


async def _estimate_travel_minutes(
    database: AsyncDatabase,
    resource_id: ObjectId,
    village: str,
    starts_at: datetime,
    ends_at: datetime,
    reservations: list[dict],
    is_operator: bool,
) -> int:
    related = [
        item for item in reservations
        if item.get("status") == "scheduled"
        and (item["operator_id"] == resource_id if is_operator else resource_id in item["machine_ids"])
    ]
    max_mins = 0
    prior = [i for i in related if i["ends_at"] <= starts_at]
    following = [i for i in related if i["starts_at"] >= ends_at]
    if prior:
        prev = max(prior, key=lambda i: i["ends_at"])
        max_mins = max(max_mins, await resolve_travel_minutes(database, prev["village"], village))
    if following:
        nxt = min(following, key=lambda i: i["starts_at"])
        max_mins = max(max_mins, await resolve_travel_minutes(database, village, nxt["village"]))
    return max_mins


async def list_eligible_bookings(database: AsyncDatabase) -> list[dict]:
    """Return unreserved, non-cancelled ready booking requests with FCFS position."""
    state = await get_schedule_state(database)
    reserved_ids = {
        str(item["booking_request_id"])
        for item in state["reservations"]
        if item.get("status") == "scheduled"
    }
    docs = await (
        database.booking_requests.find({"status": {"$in": ["received", "reviewed"]}})
        .sort("created_at", 1)
        .to_list(length=500)
    )
    queue_pos_by_day: dict[str, dict[str, int]] = {}
    results = []
    for doc in docs:
        rid = str(doc["_id"])
        if rid in reserved_ids or not doc.get("village") or not doc.get("requested_date"):
            continue
        day_str = str(doc["requested_date"])
        if day_str not in queue_pos_by_day:
            try:
                from datetime import date as date_cls
                entries = await list_queue(database, date_cls.fromisoformat(day_str))
                queue_pos_by_day[day_str] = {e["request"]["id"]: e["position"] for e in entries}
            except Exception:
                queue_pos_by_day[day_str] = {}
        rental_type = doc.get("rental_type")
        results.append({
            "id": rid,
            "farmer_name": doc.get("contact_name") or "Farmer",
            "contact_mobile": doc.get("contact_mobile"),
            "village": doc.get("village"),
            "district": doc.get("district"),
            "rental_type": rental_type,
            "requested_date": day_str,
            "status": doc.get("status"),
            "queue_position": queue_pos_by_day.get(day_str, {}).get(rid),
            "required_machine_types": list(REQUIRED_MACHINES.get(rental_type, ())),
            "schedulable": rental_type in REQUIRED_MACHINES,
        })
    results.sort(key=lambda r: (r["requested_date"], r["queue_position"] or 999))
    return results


async def build_availability_preview(
    database: AsyncDatabase,
    booking_request_id: str,
    starts_at: datetime,
    ends_at: datetime,
    selected_machine_ids: list[str],
    selected_operator_id: str | None,
) -> dict:
    request = await _load_request(database, booking_request_id)
    rental_type = request.get("rental_type")
    required_types = list(REQUIRED_MACHINES.get(rental_type, ()))
    village = request["village"]
    start_utc = starts_at.astimezone(timezone.utc)
    end_utc = ends_at.astimezone(timezone.utc)
    if start_utc >= end_utc:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_INTERVAL", "message": "End time must be after start time."},
        )
    start_local = start_utc.astimezone(LOCAL_ZONE)
    end_local = end_utc.astimezone(LOCAL_ZONE)
    duration_minutes = int((end_utc - start_utc).total_seconds() // 60)

    state = await get_schedule_state(database)
    reservations = [r for r in state["reservations"] if r.get("status") == "scheduled"]
    day_reservations = [r for r in reservations if r["starts_at"].astimezone(LOCAL_ZONE).date() == start_local.date()]
    rate_amount, rate_basis, rate_source = await _get_rate(database, request)

    # Evaluate every active operator using the exact backend reservation checks
    operators_docs = await database.operators.find({"is_active": True}).sort("employee_code", 1).to_list(length=500)
    operator_views = []
    for op in operators_docs:
        op_id = op["_id"]
        op_day_count = sum(1 for r in day_reservations if r["operator_id"] == op_id)
        reason_code, reason = None, None
        travel_mins = 0
        try:
            _check_operator_shift(op, start_utc, end_utc)
            await _check_operator_leave(database, op, start_utc, end_utc)
            travel_mins = await _estimate_travel_minutes(database, op_id, village, start_utc, end_utc, reservations, True)
            await _check_resource_travel(database, op, village, start_utc, end_utc, reservations, "operator")
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, dict) else {"code": "OPERATOR_UNAVAILABLE", "message": str(exc.detail)}
            reason_code = detail.get("code")
            reason = detail.get("message")
        operator_views.append({
            "id": str(op_id),
            "employee_code": op.get("employee_code", ""),
            "name": op.get("name", ""),
            "shift_summary": _shift_summary(op, start_local, end_local),
            "existing_assignments": op_day_count,
            "travel_minutes": travel_mins,
            "available": reason_code is None,
            "reason_code": reason_code,
            "reason": reason,
        })
    operator_views.sort(key=lambda o: (not o["available"], o["existing_assignments"], o["employee_code"]))

    # Evaluate every active machine for compatibility + real availability
    machine_docs = await database.machines.find({"is_active": True}).sort("code", 1).to_list(length=500)
    machine_views = []
    for m in machine_docs:
        m_id = m["_id"]
        m_type = m.get("machine_type", "")
        m_status = m.get("availability_status", "available")
        compatible = m_type in required_types
        reason_code, reason = None, None
        travel_mins = 0
        if not compatible:
            reason_code = "MACHINE_COMBINATION_INVALID"
            reason = f"Not compatible with {rental_type}"
        elif m_status in {"maintenance", "breakdown", "inactive"}:
            reason_code = "MACHINE_UNAVAILABLE"
            reason = f"Machine is in {m_status} status"
        else:
            try:
                travel_mins = await _estimate_travel_minutes(database, m_id, village, start_utc, end_utc, reservations, False)
                await _check_resource_travel(database, m, village, start_utc, end_utc, reservations, "machine")
            except HTTPException as exc:
                detail = exc.detail if isinstance(exc.detail, dict) else {"code": "MACHINE_UNAVAILABLE", "message": str(exc.detail)}
                reason_code = detail.get("code")
                reason = detail.get("message")
        machine_views.append({
            "id": str(m_id),
            "code": m.get("code", ""),
            "name": m.get("name", ""),
            "registration_number": m.get("registration_number"),
            "machine_type": m_type,
            "availability_status": m_status,
            "compatible": compatible,
            "travel_minutes": travel_mins,
            "available": compatible and reason_code is None,
            "reason_code": reason_code,
            "reason": reason,
        })
    machine_views.sort(key=lambda m: (not m["compatible"], not m["available"], m["code"]))

    # Build selected conflicts list
    conflicts = []
    if rental_type not in REQUIRED_MACHINES:
        conflicts.append({"code": "RENTAL_TYPE_NOT_SCHEDULABLE", "message": "Small tools use checkout instead of timed reservations."})
    if start_local.date().isoformat() != str(request["requested_date"]):
        conflicts.append({"code": "REQUESTED_DATE_MISMATCH", "message": f"Selected date must match requested date ({request['requested_date']})."})
    selected_ops = [o for o in operator_views if o["id"] == selected_operator_id]
    if selected_operator_id and (not selected_ops or not selected_ops[0]["available"]):
        msg = selected_ops[0]["reason"] if selected_ops else "Selected operator not found."
        code = selected_ops[0]["reason_code"] if selected_ops else "OPERATOR_UNAVAILABLE"
        conflicts.append({"code": code, "message": msg})
    selected_ms = [m for m in machine_views if m["id"] in selected_machine_ids]
    for m in selected_ms:
        if not m["available"]:
            conflicts.append({"code": m["reason_code"], "message": f"{m['code']}: {m['reason']}"})
    if selected_machine_ids and Counter(m["machine_type"] for m in selected_ms) != Counter(required_types):
        conflicts.append({
            "code": "MACHINE_COMBINATION_INVALID",
            "message": f"Requires exactly: {', '.join(required_types)}",
        })

    travel_est = max(
        [0, *[o["travel_minutes"] for o in selected_ops], *[m["travel_minutes"] for m in selected_ms]]
    )
    can_create = (
        len(conflicts) == 0
        and bool(selected_operator_id)
        and Counter(m["machine_type"] for m in selected_ms) == Counter(required_types)
    )
    return {
        "booking": {
            "id": str(request["_id"]),
            "farmer_name": request.get("contact_name") or "Farmer",
            "village": village,
            "rental_type": rental_type,
            "requested_date": str(request["requested_date"]),
            "status": request.get("status"),
            "required_machine_types": required_types,
            "rate_paise": rate_amount,
            "rate_basis": rate_basis,
            "rate_source": rate_source,
        },
        "duration_minutes": duration_minutes,
        "starts_at": start_utc.isoformat(),
        "ends_at": end_utc.isoformat(),
        "travel_estimate_minutes": travel_est,
        "operators": operator_views,
        "machines": machine_views,
        "conflicts": conflicts,
        "can_create": can_create,
    }
