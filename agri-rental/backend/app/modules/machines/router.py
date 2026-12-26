from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.machines.schemas import MachineCreate, MachineResponse, MachineUpdate
from app.modules.machines.service import create_machine, list_machines, update_machine

router = APIRouter(prefix="/machines", tags=["machines"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


@router.post("", response_model=MachineResponse, status_code=status.HTTP_201_CREATED)
async def add_machine(
    payload: MachineCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> MachineResponse:
    return await create_machine(database, payload)


@router.get("", response_model=list[MachineResponse])
async def get_machines(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    machine_type: str | None = Query(
        default=None,
        pattern="^(tractor|seed_drill|combine_harvester|straw_reaper|small_tool)$",
    ),
    is_active: bool | None = None,
) -> list[MachineResponse]:
    return await list_machines(database, machine_type, is_active)


@router.patch("/{machine_id}", response_model=MachineResponse)
async def edit_machine(
    payload: MachineUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    machine_id: str = Path(min_length=1, max_length=50),
) -> MachineResponse:
    return await update_machine(database, machine_id, payload)
