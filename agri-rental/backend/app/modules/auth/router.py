from typing import Annotated

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, get_current_user
from app.modules.auth.otp_schemas import (
    OtpRequestedResponse,
    OtpRequest,
    OtpVerifiedResponse,
    OtpVerifyRequest,
)
from app.modules.auth.otp_service import request_otp, verify_otp
from app.modules.auth.schemas import LoginRequest, LoginResponse
from app.modules.auth.service import login

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login_route(
    payload: LoginRequest,
    database: Annotated[AsyncDatabase, Depends(get_database)],
) -> LoginResponse:
    return await login(database, payload.phone, payload.password)


@router.get("/me", response_model=CurrentUser)
async def current_user_route(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    return user


@router.post("/otp/request", response_model=OtpRequestedResponse)
async def request_otp_route(
    payload: OtpRequest,
    database: Annotated[AsyncDatabase, Depends(get_database)],
) -> OtpRequestedResponse:
    return await request_otp(database, payload.mobile)


@router.post("/otp/verify", response_model=OtpVerifiedResponse)
async def verify_otp_route(
    payload: OtpVerifyRequest,
    database: Annotated[AsyncDatabase, Depends(get_database)],
) -> OtpVerifiedResponse:
    return await verify_otp(database, payload.mobile, payload.code)
