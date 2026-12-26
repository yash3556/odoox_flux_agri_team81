from typing import Annotated

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.settings.schemas import (
    BusinessSettingsResponse,
    BusinessSettingsUpdate,
    ServiceRateConfig,
)
from app.modules.settings.service import (
    get_settings_doc,
    list_service_rates,
    update_settings_doc,
    upsert_service_rate,
)

router = APIRouter(prefix="/settings", tags=["settings"])
ReadUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner", "operator"))]
AdminUser = Annotated[CurrentUser, Depends(require_roles("admin"))]


@router.get("", response_model=BusinessSettingsResponse)
async def read_settings(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
) -> BusinessSettingsResponse:
    return await get_settings_doc(database)


@router.patch("", response_model=BusinessSettingsResponse)
async def edit_settings(
    payload: BusinessSettingsUpdate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
) -> BusinessSettingsResponse:
    return await update_settings_doc(database, payload, user)


@router.get("/rates", response_model=list[ServiceRateConfig])
async def get_rates(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: ReadUser,
) -> list[ServiceRateConfig]:
    return await list_service_rates(database)


@router.put("/rates/{rental_type}", response_model=ServiceRateConfig)
async def set_rate(
    rental_type: str,
    payload: ServiceRateConfig,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: AdminUser,
) -> ServiceRateConfig:
    data = payload.model_copy(update={"rental_type": rental_type})
    return await upsert_service_rate(database, data, user)
