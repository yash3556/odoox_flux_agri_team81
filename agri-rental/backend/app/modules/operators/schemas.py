from datetime import datetime, time

from pydantic import BaseModel, Field, field_validator, model_validator


class OperatorCreate(BaseModel):
    employee_code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=1, max_length=120)

    @field_validator("employee_code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("Employee code must not be blank.")
        return normalized

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Operator name must not be blank.")
        return normalized


class OperatorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Operator name must not be blank.")
        return normalized


class OperatorResponse(BaseModel):
    id: str
    employee_code: str
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ShiftWindow(BaseModel):
    weekday: int = Field(ge=0, le=6)
    starts_at: time
    ends_at: time

    @model_validator(mode="after")
    def validate_order(self) -> "ShiftWindow":
        if self.starts_at.tzinfo is not None or self.ends_at.tzinfo is not None:
            raise ValueError("Weekly shift times are local wall-clock times without offsets.")
        if self.starts_at >= self.ends_at:
            raise ValueError("Shift end must be later than shift start on the same day.")
        return self


class ShiftSchedule(BaseModel):
    shifts: list[ShiftWindow] = Field(max_length=21)

    @model_validator(mode="after")
    def reject_overlaps(self) -> "ShiftSchedule":
        by_day: dict[int, list[ShiftWindow]] = {}
        for shift in self.shifts:
            by_day.setdefault(shift.weekday, []).append(shift)
        for day_shifts in by_day.values():
            ordered = sorted(day_shifts, key=lambda shift: shift.starts_at)
            if any(left.ends_at > right.starts_at for left, right in zip(ordered, ordered[1:])):
                raise ValueError("Operator shifts on the same weekday must not overlap.")
        return self


class ShiftScheduleResponse(BaseModel):
    operator_id: str
    shifts: list[ShiftWindow]
    updated_at: datetime


class OperatorLeaveCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime
    reason: str | None = Field(default=None, max_length=300)

    @field_validator("reason")
    @classmethod
    def trim_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_interval(self) -> "OperatorLeaveCreate":
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("Leave timestamps must include a timezone.")
        if self.starts_at >= self.ends_at:
            raise ValueError("Leave end must be later than leave start.")
        return self


class OperatorLeaveResponse(BaseModel):
    id: str
    operator_id: str
    starts_at: datetime
    ends_at: datetime
    reason: str | None
    created_at: datetime
