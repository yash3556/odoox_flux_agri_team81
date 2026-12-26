from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.farmers.schemas import FarmerCreate, FarmerRecognition, FarmerResponse
from app.modules.farmers.service import recognize_farmer, register_farmer

router = APIRouter(prefix="/farmers", tags=["farmers"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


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
