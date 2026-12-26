from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


class FuelRefillCreate(BaseModel):
    machine_id: str = Field(min_length=1, max_length=50)
    job_id: str | None = Field(default=None, min_length=1, max_length=50)
    liters: float = Field(gt=0, le=10_000)
    cost_paise: int = Field(gt=0, le=100_000_000)
    hour_meter: float | None = Field(default=None, ge=0, le=10_000_000)
    refilled_at: datetime | None = None
    source_note: str | None = Field(default=None, max_length=300)

    @field_validator("source_note")
    @classmethod
    def trim_source_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_refill_time(self) -> "FuelRefillCreate":
        if self.refilled_at is not None and self.refilled_at.tzinfo is None:
            raise ValueError("Refill timestamps must include a timezone.")
        return self


class FuelRefillResponse(BaseModel):
    id: str
    machine_id: str
    job_id: str | None
    liters: float
    cost_paise: int
    hour_meter: float | None
    refilled_at: datetime
    source_note: str | None
    recorded_by: str
    created_at: datetime
