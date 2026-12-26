from typing import Annotated

from fastapi import APIRouter, Depends, Path
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.scheduling.schemas import TravelTimeResponse, TravelTimeUpdate, VillagePair
from app.modules.scheduling.travel_service import (
    get_travel_time,
    list_travel_times,
    set_travel_time,
)

router = APIRouter(prefix="/village-travel-times", tags=["village-travel-times"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin"))]


@router.get("", response_model=list[TravelTimeResponse])
async def get_travel_times(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> list[TravelTimeResponse]:
    return await list_travel_times(database)


@router.put("/{from_village}/{to_village}", response_model=TravelTimeResponse)
async def update_travel_time(
    payload: TravelTimeUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
    from_village: str = Path(min_length=1, max_length=120),
    to_village: str = Path(min_length=1, max_length=120),
) -> TravelTimeResponse:
    pair = VillagePair(from_village=from_village, to_village=to_village)
    return await set_travel_time(database, pair, payload, user.id)


@router.get("/{from_village}/{to_village}", response_model=TravelTimeResponse)
async def read_travel_time(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    from_village: str = Path(min_length=1, max_length=120),
    to_village: str = Path(min_length=1, max_length=120),
) -> TravelTimeResponse:
    pair = VillagePair(from_village=from_village, to_village=to_village)
    return await get_travel_time(database, pair)
