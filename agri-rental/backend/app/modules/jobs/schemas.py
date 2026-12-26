from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


JobStatus = Literal[
    "scheduled",
    "assigned",
    "accepted",
    "in_progress",
    "awaiting_confirmation",
    "confirmation_rejected",
    "completed",
    "farmer_confirmed",
    "billed",
]


class JobCreate(BaseModel):
    reservation_id: str = Field(min_length=1, max_length=50)


class JobStart(BaseModel):
    start_hour_meter: float = Field(ge=0, le=10_000_000)


class JobReadings(BaseModel):
    end_hour_meter: float = Field(ge=0, le=10_000_000)
    actual_area_acres: float = Field(gt=0, le=1_000_000)


class FarmerConfirmationCreate(BaseModel):
    confirmed: bool
    confirmed_by: str = Field(min_length=1, max_length=120)
    remarks: str | None = Field(default=None, max_length=500)

    @field_validator("confirmed_by", "remarks")
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def rejected_confirmation_needs_remarks(self) -> "FarmerConfirmationCreate":
        if not self.confirmed and not self.remarks:
            raise ValueError("Remarks are required when the farmer rejects confirmation.")
        return self


class CompletionPhoto(BaseModel):
    media_type: Literal["image/jpeg", "image/png"]
    size_bytes: int
    uploaded_at: datetime


class FarmerConfirmationResponse(BaseModel):
    confirmed: bool
    confirmed_by: str
    remarks: str | None
    confirmed_at: datetime


class JobResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    reservation_id: str
    booking_request_id: str
    farmer_id: str
    field_id: str | None
    operator_id: str
    machine_ids: list[str]
    rental_type: str
    village: str
    status: JobStatus
    start_hour_meter: float | None
    end_hour_meter: float | None
    actual_area_acres: float | None
    completion_photo: CompletionPhoto | None
    farmer_confirmation: FarmerConfirmationResponse | None
    bill_id: str | None
    scheduled_starts_at: datetime
    scheduled_ends_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    agreed_rate_paise: int | None = None
    agreed_rate_basis: str | None = None
    farmer_name: str | None = None
    farmer_mobile: str | None = None
    field_name: str | None = None
    operator_name: str | None = None
    machine_labels: list[str] = Field(default_factory=list)
    delay_reports: list[dict] = Field(default_factory=list)
    bill_status: str | None = None
