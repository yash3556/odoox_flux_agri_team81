from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MachineType = Literal["tractor", "seed_drill", "combine_harvester", "straw_reaper", "small_tool"]
MachineCondition = Literal["excellent", "good", "fair", "needs_repair", "out_of_service"]
MachineStatus = Literal["available", "booked", "working", "maintenance", "breakdown", "inactive"]


class MachineCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    machine_type: MachineType
    model: str | None = Field(default=None, max_length=120)
    manufacturer: str | None = Field(default=None, max_length=120)
    registration_number: str | None = Field(default=None, max_length=40)
    purchase_date: str | None = None
    purchase_cost_paise: int = Field(default=0, ge=0, le=100_000_000_000)
    current_meter_hours: float = Field(default=0.0, ge=0, le=1_000_000)
    condition: MachineCondition = "good"
    availability_status: MachineStatus = "available"
    assigned_operator_id: str | None = None
    service_interval_hours: float = Field(default=250.0, gt=0, le=50_000)
    last_service_date: str | None = None
    last_service_hours: float = Field(default=0.0, ge=0, le=1_000_000)
    next_service_due_hours: float | None = Field(default=None, ge=0, le=1_000_000)
    notes: str | None = Field(default=None, max_length=1_000)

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
    model: str | None = Field(default=None, max_length=120)
    manufacturer: str | None = Field(default=None, max_length=120)
    registration_number: str | None = Field(default=None, max_length=40)
    purchase_date: str | None = None
    purchase_cost_paise: int | None = Field(default=None, ge=0, le=100_000_000_000)
    current_meter_hours: float | None = Field(default=None, ge=0, le=1_000_000)
    condition: MachineCondition | None = None
    availability_status: MachineStatus | None = None
    assigned_operator_id: str | None = None
    service_interval_hours: float | None = Field(default=None, gt=0, le=50_000)
    last_service_date: str | None = None
    last_service_hours: float | None = Field(default=None, ge=0, le=1_000_000)
    next_service_due_hours: float | None = Field(default=None, ge=0, le=1_000_000)
    notes: str | None = Field(default=None, max_length=1_000)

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
    model_config = ConfigDict(extra="ignore")

    id: str
    code: str
    name: str
    machine_type: MachineType
    is_active: bool
    model: str | None = None
    manufacturer: str | None = None
    registration_number: str | None = None
    purchase_date: str | None = None
    purchase_cost_paise: int = 0
    current_meter_hours: float = 0.0
    condition: MachineCondition = "good"
    availability_status: MachineStatus = "available"
    assigned_operator_id: str | None = None
    service_interval_hours: float = 250.0
    last_service_date: str | None = None
    last_service_hours: float = 0.0
    next_service_due_hours: float | None = None
    total_maintenance_cost_paise: int = 0
    notes: str | None = None
    created_at: datetime
    updated_at: datetime
