from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.utils.phone import normalize_indian_mobile

RequestSource = Literal["call", "whatsapp_voice_note", "missed_call", "walk_in", "sarpanch_group"]
RentalType = Literal["tractor_rotavator", "seed_drill", "combine_harvester", "small_tool"]
AreaUnit = Literal["acre", "bigha"]


class BookingRequestCreate(BaseModel):
    source: RequestSource
    farmer_id: str | None = None
    field_id: str | None = None
    group_booking_id: str | None = None
    contact_name: str | None = Field(default=None, max_length=120)
    contact_mobile: str | None = Field(default=None, max_length=20)
    village: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    rental_type: RentalType | None = None
    requested_date: date | None = None
    reported_area_value: float | None = Field(default=None, gt=0, le=1_000_000)
    reported_area_unit: AreaUnit | None = None
    crop: str | None = Field(default=None, max_length=100)
    group_name: str | None = Field(default=None, max_length=120)
    group_size: int | None = Field(default=None, ge=1, le=10_000)
    notes: str | None = Field(default=None, max_length=2_000)

    @field_validator("contact_mobile")
    @classmethod
    def normalize_mobile(cls, value: str | None) -> str | None:
        return normalize_indian_mobile(value) if value else None

    @field_validator(
        "contact_name", "village", "district", "crop", "group_name", "notes"
    )
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def area_unit_requires_value(self) -> "BookingRequestCreate":
        if (self.reported_area_value is None) != (self.reported_area_unit is None):
            raise ValueError("reported_area_value and reported_area_unit must be provided together.")
        return self


class BookingRequestUpdate(BaseModel):
    farmer_id: str | None = None
    field_id: str | None = None
    group_booking_id: str | None = None
    contact_name: str | None = Field(default=None, max_length=120)
    contact_mobile: str | None = Field(default=None, max_length=20)
    village: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    rental_type: RentalType | None = None
    requested_date: date | None = None
    reported_area_value: float | None = Field(default=None, gt=0, le=1_000_000)
    reported_area_unit: AreaUnit | None = None
    crop: str | None = Field(default=None, max_length=100)
    group_name: str | None = Field(default=None, max_length=120)
    group_size: int | None = Field(default=None, ge=1, le=10_000)
    notes: str | None = Field(default=None, max_length=2_000)

    @field_validator("contact_mobile")
    @classmethod
    def normalize_mobile(cls, value: str | None) -> str | None:
        return normalize_indian_mobile(value) if value else None

    @field_validator(
        "contact_name", "village", "district", "crop", "group_name", "notes"
    )
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class BookingRequestResponse(BaseModel):
    id: str
    source: RequestSource
    farmer_id: str | None
    field_id: str | None
    group_booking_id: str | None
    contact_name: str | None
    contact_mobile: str | None
    village: str | None
    district: str | None
    rental_type: RentalType | None
    requested_date: date | None
    reported_area_value: float | None
    reported_area_unit: AreaUnit | None
    crop: str | None
    group_name: str | None
    group_size: int | None
    notes: str | None
    status: Literal["needs_information", "received", "reviewed"]
    missing_information: list[str]
    created_at: datetime
    updated_at: datetime
