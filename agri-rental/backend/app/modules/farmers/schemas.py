from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.phone import normalize_indian_mobile
from app.modules.bookings.schemas import BookingRequestResponse
from app.modules.billing.schemas import BillResponse
from app.modules.fields.schemas import FieldResponse
from app.modules.jobs.schemas import JobResponse
from app.modules.machines.schemas import MachineResponse
from app.modules.notifications.schemas import OutboxNotification


class FarmerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    mobile: str = Field(min_length=10, max_length=20)
    village: str = Field(min_length=1, max_length=120)
    district: str = Field(min_length=1, max_length=120)

    @field_validator("name", "village", "district")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank.")
        return normalized

    @field_validator("mobile")
    @classmethod
    def normalize_mobile(cls, value: str) -> str:
        return normalize_indian_mobile(value)


class FarmerResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    mobile: str
    village: str
    district: str
    created_at: datetime
    mobile_verified_at: datetime | None = None


class FarmerRecognition(BaseModel):
    farmer: FarmerResponse
    fields: list[FieldResponse]
    past_requests: list[BookingRequestResponse]


class FarmerDashboardResponse(BaseModel):
    farmer: FarmerResponse
    fields: list[FieldResponse]
    bookings: list[BookingRequestResponse]
    jobs: list[JobResponse]
    bills: list[BillResponse]
    notifications: list[OutboxNotification]
    machines: list[MachineResponse]
