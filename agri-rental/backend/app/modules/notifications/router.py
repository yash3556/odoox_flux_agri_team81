from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.notifications.schemas import OutboxNotification
from app.modules.notifications.service import list_outbox

router = APIRouter(prefix="/notifications", tags=["notifications"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


@router.get("/outbox", response_model=list[OutboxNotification])
async def get_outbox(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    delivery_status: Literal["ready_for_preview", "missing_recipient"] | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> list[OutboxNotification]:
    return await list_outbox(database, delivery_status, page, page_size)
