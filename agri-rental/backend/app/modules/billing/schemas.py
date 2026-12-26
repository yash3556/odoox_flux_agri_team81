from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class BillResponse(BaseModel):
    id: str
    job_id: str
    reservation_id: str
    booking_request_id: str
    farmer_id: str
    rental_type: str
    machine_ids: list[str]
    operator_id: str
    rate_paise: int
    rate_basis: Literal["per_hour", "per_acre", "per_day", "per_job"]
    meter_hours: float | None
    actual_area_acres: float | None
    amount_paise: int
    status: Literal["due", "paid", "cancelled"]
    created_at: datetime
