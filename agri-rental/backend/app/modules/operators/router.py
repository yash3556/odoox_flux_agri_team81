from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.operators.schemas import (
    OperatorCreate,
    OperatorLeaveCreate,
    OperatorLeaveResponse,
    OperatorResponse,
    OperatorUpdate,
    ShiftSchedule,
    ShiftScheduleResponse,
)
from app.modules.operators.service import (
    add_operator_leave,
    create_operator,
    list_operator_leaves,
    list_operators,
    set_operator_shifts,
    update_operator,
)

router = APIRouter(prefix="/operators", tags=["operators"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


@router.post("", response_model=OperatorResponse, status_code=status.HTTP_201_CREATED)
async def add_operator(
    payload: OperatorCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> OperatorResponse:
    return await create_operator(database, payload)


@router.get("", response_model=list[OperatorResponse])
async def get_operators(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    is_active: bool | None = None,
) -> list[OperatorResponse]:
    return await list_operators(database, is_active)


@router.patch("/{operator_id}", response_model=OperatorResponse)
async def edit_operator(
    payload: OperatorUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> OperatorResponse:
    return await update_operator(database, operator_id, payload)


@router.put("/{operator_id}/shifts", response_model=ShiftScheduleResponse)
async def replace_shifts(
    payload: ShiftSchedule,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> ShiftScheduleResponse:
    return await set_operator_shifts(database, operator_id, payload)


@router.post(
    "/{operator_id}/leave",
    response_model=OperatorLeaveResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_leave(
    payload: OperatorLeaveCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> OperatorLeaveResponse:
    return await add_operator_leave(database, operator_id, payload)


@router.get("/{operator_id}/leave", response_model=list[OperatorLeaveResponse])
async def get_leaves(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> list[OperatorLeaveResponse]:
    return await list_operator_leaves(database, operator_id)
