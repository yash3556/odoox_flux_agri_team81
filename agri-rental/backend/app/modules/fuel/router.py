from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.fuel.schemas import FuelRefillCreate, FuelRefillResponse
from app.modules.fuel.service import create_fuel_refill, list_fuel_refills

router = APIRouter(prefix="/fuel", tags=["fuel"])
FieldUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "operator"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner", "operator"))]


@router.post("/refills", response_model=FuelRefillResponse, status_code=status.HTTP_201_CREATED)
async def add_refill(
    payload: FuelRefillCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
) -> FuelRefillResponse:
    return await create_fuel_refill(database, payload, user.id)


@router.get("/refills", response_model=list[FuelRefillResponse])
async def get_refills(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    machine_id: str | None = Query(default=None),
    job_id: str | None = Query(default=None),
) -> list[FuelRefillResponse]:
    return await list_fuel_refills(database, machine_id, job_id)
