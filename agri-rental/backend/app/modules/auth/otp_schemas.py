from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.modules.auth.schemas import LoginUser

from app.utils.phone import normalize_indian_mobile


class OtpRequest(BaseModel):
    mobile: str = Field(min_length=10, max_length=20)

    @field_validator("mobile")
    @classmethod
    def normalize_mobile(cls, value: str) -> str:
        return normalize_indian_mobile(value)


class OtpVerifyRequest(OtpRequest):
    code: str = Field(pattern=r"^\d{6}$")


class OtpRequestedResponse(BaseModel):
    message: str
    expires_at: datetime


class OtpVerifiedResponse(BaseModel):
    verified: bool
    mobile: str
    verified_at: datetime
    access_token: str
    user: LoginUser
