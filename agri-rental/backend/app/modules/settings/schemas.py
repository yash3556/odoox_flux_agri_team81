from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

RateBasis = Literal["per_hour", "per_acre", "per_day", "per_job"]


class ServiceRateConfig(BaseModel):
    rental_type: str
    label: str
    rate_paise: int = Field(ge=0, le=100_000_000)
    rate_basis: RateBasis
    deposit_paise: int = Field(default=0, ge=0, le=100_000_000)
    is_active: bool = True


class BusinessSettingsUpdate(BaseModel):
    business_name: str | None = Field(default=None, min_length=1, max_length=160)
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=300)
    gst_number: str | None = Field(default=None, max_length=30)
    tax_percent: float | None = Field(default=None, ge=0, le=50)
    rainfall_threshold_mm: float | None = Field(default=None, ge=1, le=1000)
    invoice_prefix: str | None = Field(default=None, min_length=1, max_length=15)
    group_discount_percent: float | None = Field(default=None, ge=0, le=50)


class BusinessSettingsResponse(BaseModel):
    business_name: str
    phone: str | None = None
    address: str | None = None
    gst_number: str | None = None
    tax_percent: float
    rainfall_threshold_mm: float
    invoice_prefix: str
    group_discount_percent: float
    updated_at: datetime | None = None
