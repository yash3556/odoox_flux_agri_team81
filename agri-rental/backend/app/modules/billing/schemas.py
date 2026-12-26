from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BillResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    invoice_number: str | None = None
    job_id: str | None = None
    reservation_id: str | None = None
    booking_request_id: str | None = None
    farmer_id: str
    farmer_name: str | None = None
    farmer_mobile: str | None = None
    village: str | None = None
    rental_type: str
    machine_ids: list[str] = Field(default_factory=list)
    operator_id: str | None = None
    rate_paise: int
    rate_basis: Literal["per_hour", "per_acre", "per_day", "per_job"]
    meter_hours: float | None = None
    actual_area_acres: float | None = None
    subtotal_paise: int | None = None
    extra_charges_paise: int = 0
    discount_paise: int = 0
    tax_paise: int = 0
    deposit_paise: int = 0
    amount_paise: int
    paid_paise: int = 0
    balance_paise: int | None = None
    payment_status: Literal["unpaid", "partially_paid", "paid"] = "unpaid"
    status: Literal["draft", "due", "partially_paid", "paid", "cancelled"]
    notes: str | None = None
    issued_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None


class BillAdjustment(BaseModel):
    extra_charges_paise: int | None = Field(default=None, ge=0, le=100_000_000)
    discount_paise: int | None = Field(default=None, ge=0, le=100_000_000)
    tax_paise: int | None = Field(default=None, ge=0, le=100_000_000)
    deposit_paise: int | None = Field(default=None, ge=0, le=100_000_000)
    notes: str | None = Field(default=None, max_length=500)


PaymentMethod = Literal["cash", "upi", "bank_transfer", "online", "online_verified"]


class PaymentCreate(BaseModel):
    amount_paise: int = Field(gt=0, le=100_000_000)
    method: PaymentMethod
    reference_number: str | None = Field(default=None, max_length=120)
    payment_date: str | None = None
    notes: str | None = Field(default=None, max_length=300)
    idempotency_key: str | None = Field(default=None, max_length=100)
    gateway_payment_id: str | None = Field(default=None, max_length=120)
    gateway_status: Literal["pending", "verified", "failed"] | None = None


class PaymentResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    receipt_number: str
    bill_id: str
    invoice_number: str | None = None
    farmer_id: str
    farmer_name: str | None = None
    village: str | None = None
    amount_paise: int
    method: PaymentMethod
    status: Literal["completed", "failed", "pending"] = "completed"
    reference_number: str | None = None
    payment_date: str | None = None
    notes: str | None = None
    recorded_by: str
    recorded_by_name: str | None = None
    paid_at: datetime
