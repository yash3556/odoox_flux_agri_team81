from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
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
    delete_operator_leave,
    get_operator_detail,
    get_operator_shifts,
    list_operator_leaves,
    list_operators,
    set_operator_shifts,
    update_operator,
    update_operator_leave,
)

router = APIRouter(prefix="/operators", tags=["operators"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]
OperatorUser = Annotated[CurrentUser, Depends(require_roles("operator"))]


@router.get("/me/dashboard")
async def operator_me_dashboard(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: OperatorUser,
) -> dict:
    if not user.operator_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "OPERATOR_PROFILE_NOT_LINKED", "message": "This user account is not linked to an operator profile."},
        )
    detail = await get_operator_detail(database, user.operator_id)
    from app.modules.jobs.enrichment import enrich_jobs
    detail["jobs"] = await enrich_jobs(database, detail.get("jobs", []))
    machines = await database.machines.find({"$or": [{"assigned_operator_id": detail["operator"]["id"]}, {"next_service_due_hours": {"$exists": True}}]}).to_list(length=50)
    alerts = []
    for m in machines:
        cur = float(m.get("current_meter_hours", 0))
        due = m.get("next_service_due_hours")
        if due is not None and cur >= float(due) - 25:
            alerts.append({"machine_id": str(m["_id"]), "code": m["code"], "name": m["name"], "current_hours": cur, "due_hours": float(due), "status": m.get("availability_status", "available")})
    detail["maintenance_alerts"] = alerts
    return detail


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
    _: ReadUser,
    is_active: bool | None = None,
) -> list[OperatorResponse]:
    return await list_operators(database, is_active)


@router.get("/{operator_id}")
async def read_operator_detail(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> dict:
    return await get_operator_detail(database, operator_id)


@router.patch("/{operator_id}", response_model=OperatorResponse)
async def edit_operator(
    payload: OperatorUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> OperatorResponse:
    return await update_operator(database, operator_id, payload)


@router.get("/{operator_id}/shifts", response_model=ShiftScheduleResponse)
async def read_shifts(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> ShiftScheduleResponse:
    return await get_operator_shifts(database, operator_id)


@router.put("/{operator_id}/shifts", response_model=ShiftScheduleResponse)
async def replace_shifts(
    payload: ShiftSchedule,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> ShiftScheduleResponse:
    return await set_operator_shifts(database, operator_id, payload)


@router.post("/{operator_id}/leave", response_model=OperatorLeaveResponse, status_code=status.HTTP_201_CREATED)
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
    _: ReadUser,
    operator_id: str = Path(min_length=1, max_length=50),
) -> list[OperatorLeaveResponse]:
    return await list_operator_leaves(database, operator_id)


@router.patch("/{operator_id}/leave/{leave_id}", response_model=OperatorLeaveResponse)
async def edit_leave(
    payload: OperatorLeaveCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
    leave_id: str = Path(min_length=1, max_length=50),
) -> OperatorLeaveResponse:
    return await update_operator_leave(database, operator_id, leave_id, payload)


@router.delete("/{operator_id}/leave/{leave_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_leave(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
    leave_id: str = Path(min_length=1, max_length=50),
) -> None:
    await delete_operator_leave(database, operator_id, leave_id)
