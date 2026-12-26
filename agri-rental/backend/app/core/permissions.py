from collections.abc import Callable
from typing import Annotated, Literal

import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.security import decode_access_token
from app.utils.phone import normalize_indian_mobile

bearer_scheme = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    id: str
    name: str
    phone: str
    role: Literal["admin", "staff", "farmer"]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    database: Annotated[AsyncDatabase, Depends(get_database)],
) -> CurrentUser:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "UNAUTHENTICATED", "message": "Valid staff authentication is required."},
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        claims = decode_access_token(credentials.credentials)
        user_id = ObjectId(claims["sub"])
        role = claims["role"]
    except (jwt.PyJWTError, ValueError, KeyError, TypeError):
        raise unauthorized from None
    if role == "farmer":
        user = await database.farmers.find_one({"_id": user_id})
        if user is None:
            raise unauthorized
    else:
        user = await database.users.find_one({"_id": user_id})
        if (
            user is None
            or not user.get("is_active", False)
            or user.get("role") != role
            or role not in {"admin", "staff"}
        ):
            raise unauthorized
    try:
        phone = normalize_indian_mobile(user["phone"])
    except (KeyError, ValueError):
        raise unauthorized from None
    return CurrentUser(
        id=str(user["_id"]),
        name=user["name"],
        phone=phone,
        role=user["role"],
    )


def require_roles(*roles: Literal["admin", "staff", "farmer"]) -> Callable:
    async def dependency(
        user: Annotated[CurrentUser, Depends(get_current_user)],
    ) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Your role cannot access this resource."},
            )
        return user

    return dependency