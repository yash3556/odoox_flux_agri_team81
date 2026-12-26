from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

MachineType = Literal["tractor", "seed_drill", "combine_harvester", "straw_reaper", "small_tool"]


class MachineCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    machine_type: MachineType

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("Machine code must not be blank.")
        return normalized

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Machine name must not be blank.")
        return normalized


class MachineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Machine name must not be blank.")
        return normalized


class MachineResponse(BaseModel):
    id: str
    code: str
    name: str
    machine_type: MachineType
    is_active: bool
    created_at: datetime
    updated_at: datetime
