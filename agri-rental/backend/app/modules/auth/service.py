from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.permissions import BACKOFFICE_ROLES
from app.core.security import create_access_token, verify_password
from app.modules.auth.schemas import LoginResponse, LoginUser
from app.utils.phone import normalize_indian_mobile


async def login(database: AsyncDatabase, phone: str, password: str) -> LoginResponse:
    try:
        normalized_phone = normalize_indian_mobile(phone)
    except ValueError:
        normalized_phone = ""
    user = await database.users.find_one({"phone": normalized_phone})
    if (
        user is None
        or not user.get("is_active", False)
        or user.get("role") not in BACKOFFICE_ROLES
        or not verify_password(password, user.get("password_hash", ""))
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Phone number or password is incorrect."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(str(user["_id"]), user["role"])
    operator_id = str(user["operator_id"]) if user.get("operator_id") else None
    return LoginResponse(
        access_token=access_token,
        user=LoginUser(
            id=str(user["_id"]),
            name=user["name"],
            role=user["role"],
            operator_id=operator_id,
        ),
    )
