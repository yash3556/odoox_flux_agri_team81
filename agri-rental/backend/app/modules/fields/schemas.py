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

    @field_validator("name", "crop")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank.")
        return normalized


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
    created_at: datetime
