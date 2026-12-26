from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.fields.schemas import (
    DistrictConversionResponse,
    DistrictConversionUpdate,
    FieldCreate,
    FieldResponse,
    FieldUpdate,
)
from app.modules.fields.service import (
    create_field,
    get_district_conversion,
    list_farmer_fields,
    set_district_conversion,
)
from app.modules.fields.field_management import (
    delete_farmer_field,
    get_farmer_field,
    update_farmer_field,
)

router = APIRouter(tags=["fields"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
FarmerUser = Annotated[CurrentUser, Depends(require_roles("farmer"))]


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


@router.get("/farmers/me/fields", response_model=list[FieldResponse])
async def get_my_fields(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> list[FieldResponse]:
    return await list_farmer_fields(database, user.id)


@router.get("/farmers/me/fields/{field_id}", response_model=FieldResponse)
async def get_my_field(
    field_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> FieldResponse:
    return await get_farmer_field(database, user.id, field_id)


@router.patch("/farmers/me/fields/{field_id}", response_model=FieldResponse)
async def edit_my_field(
    payload: FieldUpdate,
    field_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> FieldResponse:
    return await update_farmer_field(database, user.id, field_id, payload)


@router.delete("/farmers/me/fields/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_my_field(
    field_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FarmerUser,
) -> Response:
    await delete_farmer_field(database, user.id, field_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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


@router.patch("/farmers/{farmer_id}/fields/{field_id}", response_model=FieldResponse)
async def edit_farmer_field(
    payload: FieldUpdate,
    farmer_id: str,
    field_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> FieldResponse:
    return await update_farmer_field(database, farmer_id, field_id, payload)


@router.delete(
    "/farmers/{farmer_id}/fields/{field_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_farmer_field(
    farmer_id: str,
    field_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> Response:
    await delete_farmer_field(database, farmer_id, field_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
