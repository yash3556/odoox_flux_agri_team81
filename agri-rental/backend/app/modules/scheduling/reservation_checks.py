from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.modules.scheduling.schemas import ReservationCreate
from app.modules.scheduling.travel_service import resolve_travel_minutes

LOCAL_ZONE = ZoneInfo("Asia/Kolkata")
REQUIRED_MACHINES = {
    "tractor_rotavator": ("tractor",),
    "seed_drill": ("tractor", "seed_drill"),
    "combine_harvester": ("combine_harvester",),
    "straw_reaper": ("straw_reaper",),
}
STANDARD_RATES = {
    "tractor_rotavator": (100_000, "per_hour"),
    "seed_drill": (90_000, "per_acre"),
    "combine_harvester": (200_000, "per_acre"),
}


def _invalid_id() -> HTTPException:
    return HTTPException(
        status_code=400,
        detail={"code": "INVALID_RESERVATION_RESOURCE_ID", "message": "A selected resource ID is invalid."},
    )


async def _load_request(database: AsyncDatabase, request_id: str) -> dict:
    try:
        identifier = ObjectId(request_id)
    except InvalidId:
        raise _invalid_id() from None
    request = await database.booking_requests.find_one({"_id": identifier})
    if request is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "BOOKING_REQUEST_NOT_FOUND", "message": "Booking request was not found."},
        )
    if request.get("status") not in {"received", "reviewed"}:
        raise HTTPException(
            status_code=409,
            detail={"code": "REQUEST_NOT_READY", "message": "Complete the booking request before scheduling it."},
        )
    if not request.get("village") or not request.get("requested_date"):
        raise HTTPException(
            status_code=409,
            detail={"code": "REQUEST_MISSING_SCHEDULING_DATA", "message": "Village and requested date are required."},
        )
    return request


async def _load_resources(database: AsyncDatabase, payload: ReservationCreate) -> tuple[list[dict], dict]:
    try:
        machine_oids = [ObjectId(value) for value in payload.machine_ids]
        operator_oid = ObjectId(payload.operator_id)
    except InvalidId:
        raise _invalid_id() from None
    machines = []
    for machine_oid in machine_oids:
        machine = await database.machines.find_one({"_id": machine_oid})
        if machine is None or not machine.get("is_active"):
            raise HTTPException(
                status_code=409,
                detail={"code": "MACHINE_UNAVAILABLE", "message": "A selected machine is missing or inactive."},
            )
        machines.append(machine)
    operator = await database.operators.find_one({"_id": operator_oid})
    if operator is None or not operator.get("is_active"):
        raise HTTPException(
            status_code=409,
            detail={"code": "OPERATOR_UNAVAILABLE", "message": "Selected operator is missing or inactive."},
        )
    return machines, operator


def _check_machine_types(rental_type: str, machines: list[dict]) -> None:
    required = REQUIRED_MACHINES.get(rental_type)
    if required is None:
        raise HTTPException(
            status_code=422,
            detail={"code": "RENTAL_TYPE_NOT_SCHEDULABLE", "message": "Small-tool requests use checkout, not a timed machine reservation."},
        )
    if Counter(machine["machine_type"] for machine in machines) != Counter(required):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "MACHINE_COMBINATION_INVALID",
                "message": f"{rental_type} requires exactly these machine types: {', '.join(required)}.",
            },
        )


def shift_windows_for_range(operator: dict, start_local: datetime, end_local: datetime) -> list[tuple[datetime, datetime]]:
    """Build IST shift windows covering start/end dates, supporting overnight shifts."""
    windows: list[tuple[datetime, datetime]] = []
    candidate_days = {
        start_local.date() - timedelta(days=1),
        start_local.date(),
        end_local.date(),
    }
    for day in sorted(candidate_days):
        for shift in operator.get("shifts", []):
            if shift["weekday"] != day.weekday():
                continue
            s_time = time.fromisoformat(shift["starts_at"])
            e_time = time.fromisoformat(shift["ends_at"])
            s_dt = datetime.combine(day, s_time, LOCAL_ZONE)
            e_day = day + timedelta(days=1) if e_time <= s_time else day
            e_dt = datetime.combine(e_day, e_time, LOCAL_ZONE)
            windows.append((s_dt, e_dt))
    return windows


def _check_operator_shift(operator: dict, starts_at: datetime, ends_at: datetime) -> None:
    start_local = starts_at.astimezone(LOCAL_ZONE)
    end_local = ends_at.astimezone(LOCAL_ZONE)
    if (ends_at - starts_at).total_seconds() > 24 * 3600:
        raise HTTPException(
            status_code=422,
            detail={"code": "RESERVATION_CROSSES_LOCAL_DAY", "message": "A single reservation cannot exceed 24 hours."},
        )
    available = any(
        w_start <= start_local and end_local <= w_end
        for w_start, w_end in shift_windows_for_range(operator, start_local, end_local)
    )
    if not available:
        raise HTTPException(
            status_code=409,
            detail={"code": "OUTSIDE_OPERATOR_SHIFT", "message": "The job does not fit inside an operator shift."},
        )


async def _check_operator_leave(
    database: AsyncDatabase, operator: dict, starts_at: datetime, ends_at: datetime
) -> None:
    leave = await database.operator_leaves.find_one(
        {
            "operator_id": operator["_id"],
            "starts_at": {"$lt": ends_at},
            "ends_at": {"$gt": starts_at},
        }
    )
    if leave:
        raise HTTPException(
            status_code=409,
            detail={"code": "OPERATOR_ON_LEAVE", "message": "The selected operator is on leave during this job."},
        )


async def _check_resource_travel(
    database: AsyncDatabase,
    resource: dict,
    village: str,
    starts_at: datetime,
    ends_at: datetime,
    reservations: list[dict],
    resource_name: str,
) -> None:
    related = [
        item
        for item in reservations
        if item.get("status") == "scheduled"
        and (item["operator_id"] == resource["_id"] if resource_name == "operator" else resource["_id"] in item["machine_ids"])
    ]
    previous = []
    following = []
    for item in related:
        if item["starts_at"] < ends_at and starts_at < item["ends_at"]:
            raise HTTPException(
                status_code=409,
                detail={"code": "RESOURCE_TIME_CONFLICT", "message": f"{resource_name} is already reserved during this time."},
            )
        if item["ends_at"] <= starts_at:
            previous.append(item)
        elif item["starts_at"] >= ends_at:
            following.append(item)
    if previous:
        prior = max(previous, key=lambda item: item["ends_at"])
        minutes = await resolve_travel_minutes(database, prior["village"], village)
        if starts_at < prior["ends_at"] + timedelta(minutes=minutes):
            raise HTTPException(
                status_code=409,
                detail={"code": "INSUFFICIENT_TRAVEL_BUFFER", "message": f"{resource_name} needs {minutes} minutes to travel from {prior['village']} to {village}."},
            )
    if following:
        upcoming = min(following, key=lambda item: item["starts_at"])
        minutes = await resolve_travel_minutes(database, village, upcoming["village"])
        if ends_at + timedelta(minutes=minutes) > upcoming["starts_at"]:
            raise HTTPException(
                status_code=409,
                detail={"code": "INSUFFICIENT_TRAVEL_BUFFER", "message": f"{resource_name} needs {minutes} minutes to travel from {village} to {upcoming['village']}."},
            )


async def _get_rate(database: AsyncDatabase, request: dict) -> tuple[int | None, str | None, str]:
    group_id = request.get("group_booking_id")
    if group_id:
        group = await database.booking_requests.find_one({"_id": group_id})
        if group and group.get("agreed_rate_paise") is not None:
            return group["agreed_rate_paise"], group["agreed_rate_basis"], "group_agreed"
    if hasattr(database, "service_rates"):
        configured = await database.service_rates.find_one(
            {"rental_type": request["rental_type"], "is_active": True}
        )
        if configured is not None:
            return int(configured["rate_paise"]), configured["rate_basis"], "configured_rate"
    rate = STANDARD_RATES.get(request["rental_type"])
    if rate:
        return rate[0], rate[1], "pdf_standard"
    return None, None, "not_configured"


async def validate_reservation(
    database: AsyncDatabase,
    payload: ReservationCreate,
    reservations: list[dict],
    requested_date_override: date | None = None,
) -> dict:
    request = await _load_request(database, payload.booking_request_id)
    machines, operator = await _load_resources(database, payload)
    _check_machine_types(request["rental_type"], machines)
    starts_at = payload.starts_at.astimezone(timezone.utc)
    ends_at = payload.ends_at.astimezone(timezone.utc)
    local_date = starts_at.astimezone(LOCAL_ZONE).date().isoformat()
    expected_date = requested_date_override.isoformat() if requested_date_override else request["requested_date"]
    if expected_date != local_date:
        raise HTTPException(
            status_code=422,
            detail={"code": "REQUESTED_DATE_MISMATCH", "message": "Reservation date must match the farmer's requested date."},
        )
    _check_operator_shift(operator, starts_at, ends_at)
    await _check_operator_leave(database, operator, starts_at, ends_at)
    for machine in machines:
        if machine.get("availability_status") in {"maintenance", "breakdown", "inactive"}:
            raise HTTPException(
                status_code=409,
                detail={"code": "MACHINE_UNAVAILABLE", "message": f"Machine {machine.get('code', '')} is in {machine.get('availability_status')} status."},
            )
        await _check_resource_travel(
            database, machine, request["village"], starts_at, ends_at, reservations, "machine"
        )
    await _check_resource_travel(
        database, operator, request["village"], starts_at, ends_at, reservations, "operator"
    )
    rate_amount, rate_basis, rate_source = await _get_rate(database, request)
    return {
        "_id": ObjectId(),
        "booking_request_id": request["_id"],
        "rental_type": request["rental_type"],
        "village": request["village"],
        "machine_ids": [machine["_id"] for machine in machines],
        "machine_codes": [machine["code"] for machine in machines],
        "machine_types": [machine["machine_type"] for machine in machines],
        "operator_id": operator["_id"],
        "operator_code": operator["employee_code"],
        "starts_at": starts_at,
        "ends_at": ends_at,
        "agreed_rate_paise": rate_amount,
        "agreed_rate_basis": rate_basis,
        "rate_source": rate_source,
        "status": "scheduled",
        "rainfall_flags": [],
        "created_at": datetime.now(timezone.utc),
    }
