from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.phone import normalize_indian_mobile
from app.modules.bookings.schemas import BookingRequestResponse
from app.modules.billing.schemas import BillResponse
from app.modules.fields.schemas import FieldResponse
from app.modules.jobs.schemas import JobResponse
from app.modules.machines.schemas import MachineResponse
from app.modules.notifications.schemas import OutboxNotification


class FarmerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    mobile: str = Field(min_length=10, max_length=20)
    village: str = Field(min_length=1, max_length=120)
    district: str = Field(min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    state: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    preferred_language: Literal["hindi", "english"] = "english"
    profile_picture_url: str | None = Field(default=None, max_length=1_000)

    @field_validator("name", "village", "district", "state", "address")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank.")
        return normalized

    @field_validator("mobile")
    @classmethod
    def normalize_mobile(cls, value: str) -> str:
        return normalize_indian_mobile(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if normalized and "@" not in normalized:
            raise ValueError("Enter a valid email address.")
        return normalized or None


class FarmerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    village: str | None = Field(default=None, min_length=1, max_length=120)
    district: str | None = Field(default=None, min_length=1, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    preferred_language: Literal["hindi", "english"] | None = None

    @field_validator("name", "village", "district", "state", "address")
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if normalized and "@" not in normalized:
            raise ValueError("Enter a valid email address.")
        return normalized or None


class FarmerResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    mobile: str
    village: str
    district: str
    email: str | None = None
    state: str | None = None
    address: str | None = None
    preferred_language: Literal["hindi", "english"] = "english"
    profile_picture_url: str | None = None
    created_at: datetime
    mobile_verified_at: datetime | None = None
    updated_at: datetime | None = None


class FarmerRecognition(BaseModel):
    farmer: FarmerResponse
    fields: list[FieldResponse]
    past_requests: list[BookingRequestResponse]


class FarmerDashboardResponse(BaseModel):
    farmer: FarmerResponse
    fields: list[FieldResponse]
    bookings: list[BookingRequestResponse]
    jobs: list[JobResponse]
    bills: list[BillResponse]
    notifications: list[OutboxNotification]
    machines: list[MachineResponse]
