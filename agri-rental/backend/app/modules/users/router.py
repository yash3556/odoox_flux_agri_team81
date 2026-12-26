from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.users.schemas import BackofficeRole, UserCreate, UserResponse, UserUpdate
from app.modules.users.service import create_user, list_users, update_user

router = APIRouter(prefix="/users", tags=["users"])
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin"))]


@router.get("", response_model=list[UserResponse])
async def get_users(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: AdminUser,
    role: BackofficeRole | None = Query(default=None),
) -> list[UserResponse]:
    return await list_users(database, role)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def add_user(
    payload: UserCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
) -> UserResponse:
    return await create_user(database, payload, user)


@router.patch("/{user_id}", response_model=UserResponse)
async def edit_user(
    payload: UserUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
    user_id: str = Path(min_length=1, max_length=50),
) -> UserResponse:
    return await update_user(database, user_id, payload, user)
