from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.bookings.schemas import (
    BookingRequestCreate,
    BookingRequestResponse,
    BookingRequestUpdate,
)
from app.modules.bookings.service import (
    create_booking_request,
    list_booking_requests,
    update_booking_request,
)

router = APIRouter(prefix="/booking-requests", tags=["booking-requests"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
FarmerUser = Annotated[CurrentUser, Depends(require_roles("farmer"))]


@router.post("", response_model=BookingRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: BookingRequestCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> BookingRequestResponse:
    return await create_booking_request(database, payload)


@router.post("/me", response_model=BookingRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_farmer_request(
    payload: BookingRequestCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> BookingRequestResponse:
    farmer_payload = payload.model_copy(
        update={
            "farmer_id": user.id,
            "contact_name": user.name,
            "contact_mobile": user.phone,
        }
    )
    return await create_booking_request(database, farmer_payload)


@router.get("", response_model=list[BookingRequestResponse])
async def get_requests(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    farmer_id: str | None = None,
    group_booking_id: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> list[BookingRequestResponse]:
    return await list_booking_requests(
        database, farmer_id, group_booking_id, page, page_size
    )


@router.patch("/{request_id}", response_model=BookingRequestResponse)
async def update_request(
    payload: BookingRequestUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    request_id: str = Path(min_length=1, max_length=50),
) -> BookingRequestResponse:
    return await update_booking_request(database, request_id, payload)
