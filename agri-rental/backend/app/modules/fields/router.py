from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.fields.schemas import (
    DistrictConversionResponse,
    DistrictConversionUpdate,
    FieldCreate,
    FieldResponse,
)
from app.modules.fields.service import (
    create_field,
    get_district_conversion,
    list_farmer_fields,
    set_district_conversion,
)

router = APIRouter(tags=["fields"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


@router.put(
    "/district-conversions/{district}",
    response_model=DistrictConversionResponse,
)
async def update_district_conversion(
    payload: DistrictConversionUpdate,
    user: StaffUser,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    district: str = Path(min_length=1, max_length=120),
) -> DistrictConversionResponse:
    return await set_district_conversion(database, district, payload, user.id)


@router.get(
    "/district-conversions/{district}",
    response_model=DistrictConversionResponse,
)
async def read_district_conversion(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    district: str = Path(min_length=1, max_length=120),
) -> DistrictConversionResponse:
    return await get_district_conversion(database, district)


@router.post(
    "/farmers/{farmer_id}/fields",
    response_model=FieldResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_field(
    payload: FieldCreate,
    farmer_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> FieldResponse:
    return await create_field(database, farmer_id, payload)


@router.get("/farmers/{farmer_id}/fields", response_model=list[FieldResponse])
async def get_farmer_fields(
    farmer_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> list[FieldResponse]:
    return await list_farmer_fields(database, farmer_id)
