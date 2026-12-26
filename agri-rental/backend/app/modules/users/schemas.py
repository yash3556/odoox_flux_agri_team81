from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.utils.phone import normalize_indian_mobile

BackofficeRole = Literal["admin", "staff", "owner", "operator"]


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=6, max_length=128)
    role: BackofficeRole
    operator_id: str | None = None

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name must not be blank.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        return normalize_indian_mobile(value)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    password: str | None = Field(default=None, min_length=6, max_length=128)
    role: BackofficeRole | None = None
    is_active: bool | None = None
    operator_id: str | None = None


class UserResponse(BaseModel):
    id: str
    name: str
    phone: str
    role: BackofficeRole
    is_active: bool
    operator_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
