from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class DistrictConversionUpdate(BaseModel):
    bigha_acres: float = Field(gt=0, le=100)
    source_note: str = Field(min_length=3, max_length=300)

    @field_validator("source_note")
    @classmethod
    def require_source_note(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("A conversion source note is required.")
        return normalized


class DistrictConversionResponse(BaseModel):
    district: str
    bigha_acres: float
    source_note: str
    updated_at: datetime


class FieldCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    area_value: float = Field(gt=0, le=1_000_000)
    area_unit: Literal["acre", "bigha"]
    crop: str = Field(min_length=1, max_length=100)
    soil_type: str | None = Field(default=None, max_length=100)
    village: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    irrigation_type: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=1_000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator(
        "name",
        "crop",
        "soil_type",
        "village",
        "district",
        "state",
        "address",
        "irrigation_type",
        "notes",
    )
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank.")
        return normalized


class FieldUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    area_value: float | None = Field(default=None, gt=0, le=1_000_000)
    area_unit: Literal["acre", "bigha"] | None = None
    crop: str | None = Field(default=None, min_length=1, max_length=100)
    soil_type: str | None = Field(default=None, max_length=100)
    village: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    irrigation_type: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=1_000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator(
        "name",
        "crop",
        "soil_type",
        "village",
        "district",
        "state",
        "address",
        "irrigation_type",
        "notes",
    )
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class FieldResponse(BaseModel):
    id: str
    farmer_id: str
    name: str
    village: str
    district: str
    area_value: float
    area_unit: Literal["acre", "bigha"]
    conversion_acres_per_unit: float
    area_acres: float
    crop: str
    soil_type: str | None = None
    state: str | None = None
    address: str | None = None
    irrigation_type: str | None = None
    notes: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    created_at: datetime
    updated_at: datetime | None = None
