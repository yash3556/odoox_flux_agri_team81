from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.villages.schemas import VillageCreate, VillageResponse, VillageUpdate
from app.modules.villages.service import create_village, list_villages, update_village

router = APIRouter(prefix="/villages", tags=["villages"])
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin"))]


@router.get("", response_model=list[VillageResponse])
async def get_villages(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
) -> list[VillageResponse]:
    return await list_villages(database, search, is_active)


@router.post("", response_model=VillageResponse, status_code=status.HTTP_201_CREATED)
async def add_village(
    payload: VillageCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
) -> VillageResponse:
    return await create_village(database, payload, user)


@router.patch("/{village_id}", response_model=VillageResponse)
async def edit_village(
    payload: VillageUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
    village_id: str = Path(min_length=1, max_length=50),
) -> VillageResponse:
    return await update_village(database, village_id, payload, user)
