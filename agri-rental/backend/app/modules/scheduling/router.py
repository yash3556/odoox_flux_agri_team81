from typing import Annotated

from datetime import date
from fastapi import APIRouter, Depends, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.scheduling.availability_preview import (
    build_availability_preview,
    list_eligible_bookings,
)
from app.modules.scheduling.calendar_service import get_day_calendar, get_week_calendar
from app.modules.scheduling.schemas import (
    AvailabilityPreviewRequest,
    QueueEntry,
    QueueOverrideCreate,
    DayCalendar,
    ManualRescheduleCreate,
    ReservationCreate,
    ReservationResponse,
    RainfallResponse,
    RainfallUpdate,
    TravelTimeResponse,
    TravelTimeUpdate,
    WeekCalendar,
    VillagePair,
)
from app.modules.scheduling.travel_service import (
    get_travel_time,
    list_travel_times,
    set_travel_time,
)
from app.modules.scheduling.queue_service import (
    list_queue,
    override_queue_position,
)
from app.modules.scheduling.reservation_service import (
    create_reservation,
    list_reservations_for_day,
)
from app.modules.scheduling.rescheduling_service import manually_reschedule
from app.modules.scheduling.rainfall_service import list_rainfall, record_daily_rainfall

router = APIRouter(prefix="/scheduling", tags=["scheduling"])
travel_router = APIRouter(prefix="/village-travel-times", tags=["village-travel-times"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin"))]


@router.get("/queue", response_model=list[QueueEntry])
async def get_queue(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    requested_date: date | None = Query(default=None),
) -> list[QueueEntry]:
    return await list_queue(database, requested_date)


@router.post("/queue/{request_id}/override")
async def override_queue(
    payload: QueueOverrideCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
    request_id: str = Path(min_length=1, max_length=50),
) -> dict:
    return await override_queue_position(database, request_id, payload.reason, user.id)


@router.get("/eligible-bookings")
async def get_eligible_bookings_route(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> list[dict]:
    return await list_eligible_bookings(database)


@router.post("/availability-preview")
async def preview_reservation_availability(
    payload: AvailabilityPreviewRequest,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> dict:
    return await build_availability_preview(
        database=database,
        booking_request_id=payload.booking_request_id,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        selected_machine_ids=payload.machine_ids,
        selected_operator_id=payload.operator_id,
    )


@router.post(
    "/reservations", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED
)
async def reserve_resources(
    payload: ReservationCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> ReservationResponse:
    return await create_reservation(database, payload)


@router.get("/reservations", response_model=list[ReservationResponse])
async def get_day_reservations(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    day: date | None = Query(default=None),
) -> list[ReservationResponse]:
    return await list_reservations_for_day(database, day)


@router.get("/calendar/day", response_model=DayCalendar)
async def get_calendar_day(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    day: date = Query(),
) -> DayCalendar:
    return await get_day_calendar(database, day)


@router.get("/calendar/week", response_model=WeekCalendar)
async def get_calendar_week(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    week_of: date = Query(),
) -> WeekCalendar:
    return await get_week_calendar(database, week_of)


@router.put("/rainfall/{village}/{day}", response_model=RainfallResponse)
async def set_village_rainfall(
    payload: RainfallUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    village: str = Path(min_length=1, max_length=120),
    day: date = Path(),
) -> RainfallResponse:
    return await record_daily_rainfall(database, village, day, payload, user.id)


@router.get("/rainfall", response_model=list[RainfallResponse])
async def get_village_rainfall(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    start_day: date = Query(),
    end_day: date = Query(),
    village: str | None = Query(default=None, max_length=120),
) -> list[RainfallResponse]:
    return await list_rainfall(database, start_day, end_day, village)


@router.post(
    "/reservations/{reservation_id}/reschedule",
    response_model=ReservationResponse,
)
async def reschedule_job(
    payload: ManualRescheduleCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    reservation_id: str = Path(min_length=1, max_length=50),
) -> ReservationResponse:
    return await manually_reschedule(database, reservation_id, payload, user.id)


@travel_router.get("", response_model=list[TravelTimeResponse])
async def get_travel_time_configs(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> list[TravelTimeResponse]:
    return await list_travel_times(database)


@travel_router.put("/{from_village}/{to_village}", response_model=TravelTimeResponse)
async def update_travel_time(
    payload: TravelTimeUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
    from_village: str = Path(min_length=1, max_length=120),
    to_village: str = Path(min_length=1, max_length=120),
) -> TravelTimeResponse:
    pair = VillagePair(from_village=from_village, to_village=to_village)
    return await set_travel_time(database, pair, payload, user.id)


@travel_router.get("/{from_village}/{to_village}", response_model=TravelTimeResponse)
async def read_travel_time(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    from_village: str = Path(min_length=1, max_length=120),
    to_village: str = Path(min_length=1, max_length=120),
) -> TravelTimeResponse:
    pair = VillagePair(from_village=from_village, to_village=to_village)
    return await get_travel_time(database, pair)
