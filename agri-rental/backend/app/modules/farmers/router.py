from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.fields.schemas import FieldCreate, FieldResponse
from app.modules.fields.service import create_field
from app.modules.farmers.schemas import (
    FarmerCreate,
    FarmerDashboardResponse,
    FarmerRecognition,
    FarmerResponse,
    FarmerUpdate,
)
from app.modules.farmers.service import (
    get_farmer_dashboard,
    get_farmer_profile,
    list_farmers,
    recognize_farmer,
    register_farmer,
    update_farmer_profile,
)

router = APIRouter(prefix="/farmers", tags=["farmers"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadStaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]
FarmerUser = Annotated[CurrentUser, Depends(require_roles("farmer"))]


@router.get("")
async def get_farmers_list(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadStaffUser,
    search: str | None = Query(default=None),
    village: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> dict:
    return await list_farmers(database, search, village, page, page_size)


@router.post("", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
async def create_farmer(
    payload: FarmerCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> FarmerResponse:
    return await register_farmer(database, payload)


@router.get("/lookup", response_model=FarmerRecognition)
async def lookup_farmer(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    mobile: str = Query(min_length=10, max_length=20),
) -> FarmerRecognition:
    try:
        farmer = await recognize_farmer(database, mobile)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_MOBILE", "message": str(exc)},
        ) from exc
    if farmer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "FARMER_NOT_FOUND", "message": "No farmer is registered with this mobile number."},
        )
    return farmer


@router.get("/me/dashboard", response_model=FarmerDashboardResponse)
async def read_farmer_dashboard(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> FarmerDashboardResponse:
    return await get_farmer_dashboard(database, user.id)


@router.get("/me/profile", response_model=FarmerResponse)
async def read_farmer_profile(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> FarmerResponse:
    return await get_farmer_profile(database, user.id)


@router.patch("/me/profile", response_model=FarmerResponse)
async def edit_farmer_profile(
    payload: FarmerUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> FarmerResponse:
    return await update_farmer_profile(database, user.id, payload)


@router.post("/me/fields", response_model=FieldResponse, status_code=status.HTTP_201_CREATED)
async def add_farmer_field(
    payload: FieldCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> FieldResponse:
    return await create_field(database, user.id, payload)


@router.get("/{farmer_id}", response_model=FarmerResponse)
async def read_farmer_by_id(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadStaffUser,
    farmer_id: str = Path(min_length=1, max_length=50),
) -> FarmerResponse:
    return await get_farmer_profile(database, farmer_id)


@router.patch("/{farmer_id}", response_model=FarmerResponse)
async def edit_farmer_by_id(
    payload: FarmerUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    farmer_id: str = Path(min_length=1, max_length=50),
) -> FarmerResponse:
    return await update_farmer_profile(database, farmer_id, payload)
