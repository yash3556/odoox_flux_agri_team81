from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.billing.schemas import BillResponse
from app.modules.billing.service import get_bill, list_bills

router = APIRouter(prefix="/billing", tags=["billing"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


@router.get("/bills", response_model=list[BillResponse])
async def get_bills(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    farmer_id: str | None = Query(default=None),
) -> list[BillResponse]:
    return await list_bills(database, farmer_id)


@router.get("/bills/{bill_id}", response_model=BillResponse)
async def read_bill(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> BillResponse:
    return await get_bill(database, bill_id)
