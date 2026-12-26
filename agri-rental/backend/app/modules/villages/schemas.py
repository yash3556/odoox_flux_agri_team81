from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class VillageCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    district: str = Field(default="Indore", min_length=1, max_length=120)
    tehsil: str | None = Field(default=None, max_length=120)
    pincode: str | None = Field(default=None, max_length=10)
    distance_from_hub_km: float | None = Field(default=None, ge=0, le=500)
    sarpanch_name: str | None = Field(default=None, max_length=120)
    sarpanch_phone: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("name", "district")
    @classmethod
    def clean_required(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class VillageUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    district: str | None = Field(default=None, min_length=1, max_length=120)
    tehsil: str | None = Field(default=None, max_length=120)
    pincode: str | None = Field(default=None, max_length=10)
    distance_from_hub_km: float | None = Field(default=None, ge=0, le=500)
    sarpanch_name: str | None = Field(default=None, max_length=120)
    sarpanch_phone: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None


class VillageResponse(BaseModel):
    id: str
    name: str
    district: str
    tehsil: str | None = None
    pincode: str | None = None
    distance_from_hub_km: float | None = None
    sarpanch_name: str | None = None
    sarpanch_phone: str | None = None
    notes: str | None = None
    is_active: bool = True
    farmer_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
