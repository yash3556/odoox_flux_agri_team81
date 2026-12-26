from datetime import datetime

from pydantic import BaseModel, Field, field_validator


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

