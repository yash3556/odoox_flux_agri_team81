from datetime import date, datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator, model_validator

from app.modules.bookings.schemas import BookingRequestResponse

class TravelTimeUpdate(BaseModel):
    travel_minutes: int = Field(ge=1, le=1440)


class TravelTimeResponse(BaseModel):
    from_village: str
    to_village: str
    travel_minutes: int
    configured: bool
    updated_at: datetime | None = None


def normalize_village(value: str) -> tuple[str, str]:
    display = " ".join(value.split())
    if not display:
        raise ValueError("Village name must not be blank.")
    return display, display.casefold()


class VillagePair(BaseModel):
    from_village: str = Field(min_length=1, max_length=120)
    to_village: str = Field(min_length=1, max_length=120)

    @field_validator("from_village", "to_village")
    @classmethod
    def clean_village(cls, value: str) -> str:
        return normalize_village(value)[0]


class QueueOverrideCreate(BaseModel):
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def trim_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 5:
            raise ValueError("Override reason must contain at least five non-space characters.")
        return normalized


class QueueEntry(BaseModel):
    position: int
    request: BookingRequestResponse
    override_reason: str | None = None


class ReservationCreate(BaseModel):
    booking_request_id: str = Field(min_length=1, max_length=50)
    machine_ids: list[str] = Field(min_length=1, max_length=2)
    operator_id: str = Field(min_length=1, max_length=50)
    starts_at: datetime
    ends_at: datetime

    @field_validator("machine_ids")
    @classmethod
    def unique_machines(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("A machine can only be listed once.")
        return values

    @model_validator(mode="after")
    def validate_interval(self) -> "ReservationCreate":
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("Reservation timestamps must include a timezone.")
        if self.starts_at >= self.ends_at:
            raise ValueError("Reservation end must be later than reservation start.")
        if (self.ends_at - self.starts_at).total_seconds() > 24 * 3600:
            raise ValueError("A single reservation cannot exceed 24 hours.")
        return self


class RainfallFlag(BaseModel):
    rainfall_key: str
    village: str
    day: date
    rainfall_mm: float
    threshold_mm: float
    staff_rescheduled: bool


class ReservationResponse(BaseModel):
    id: str
    booking_request_id: str
    rental_type: str
    village: str
    machine_ids: list[str]
    operator_id: str
    starts_at: datetime
    ends_at: datetime
    agreed_rate_paise: int | None
    agreed_rate_basis: str | None
    rate_source: str
    status: str
    rainfall_flags: list[RainfallFlag] = Field(default_factory=list)
    has_job: bool = False


class ManualRescheduleCreate(ReservationCreate):
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def trim_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 5:
            raise ValueError("Reschedule reason must contain at least five non-space characters.")
        return normalized


class RainfallUpdate(BaseModel):
    rainfall_mm: float = Field(ge=0, le=2000)
    source_note: str | None = Field(default=None, max_length=300)

    @field_validator("source_note")
    @classmethod
    def trim_source_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class RainfallResponse(BaseModel):
    id: str
    village: str
    day: date
    rainfall_mm: float
    threshold_mm: float
    threshold_reached: bool
    source_note: str | None
    affected_reservation_ids: list[str]
    updated_at: datetime


class AvailableWindow(BaseModel):
    starts_at: datetime
    ends_at: datetime


class CalendarReservation(BaseModel):
    id: str
    booking_request_id: str
    rental_type: str
    village: str
    starts_at: datetime
    ends_at: datetime
    rainfall_flags: list[RainfallFlag] = Field(default_factory=list)


class MachineCalendar(BaseModel):
    id: str
    code: str
    name: str
    machine_type: str
    availability_status: str = "available"
    unavailable_reason: str | None = None
    available_windows: list[AvailableWindow]
    reservations: list[CalendarReservation]


class OperatorCalendar(BaseModel):
    id: str
    employee_code: str
    name: str
    unavailable_reason: str | None = None
    available_windows: list[AvailableWindow]
    reservations: list[CalendarReservation]
    leaves: list[dict] = Field(default_factory=list)


class DayCalendar(BaseModel):
    day: date
    machines: list[MachineCalendar]
    operators: list[OperatorCalendar]


class WeekCalendar(BaseModel):
    week_start: date
    days: list[DayCalendar]


class ReservationDayResponse(BaseModel):
    day: date
    reservations: list[ReservationResponse]


class AvailabilityPreviewRequest(BaseModel):
    booking_request_id: str = Field(min_length=1, max_length=50)
    starts_at: datetime
    ends_at: datetime
    machine_ids: list[str] = Field(default_factory=list, max_length=4)
    operator_id: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def check_tz(self) -> "AvailabilityPreviewRequest":
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("Timestamps must include timezone.")
        return self

