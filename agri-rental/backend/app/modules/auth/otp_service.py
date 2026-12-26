import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.security import create_access_token
from app.utils.phone import normalize_indian_mobile


def _keyed_otp_hash(mobile: str, challenge_id: ObjectId, code: str, pepper: str) -> str:
    message = f"{mobile}:{challenge_id}:{code}".encode("utf-8")
    return hmac.new(pepper.encode("utf-8"), message, hashlib.sha256).hexdigest()


def send_console_otp(mobile: str, code: str) -> None:
    print(f"[DEMO OTP] destination=+91{mobile} code={code}")


async def _reserve_otp_send(database: AsyncDatabase, mobile: str, now: datetime) -> None:
    settings = get_settings()
    cooldown_cutoff = now - timedelta(seconds=settings.otp_resend_cooldown_seconds)
    hourly_cutoff = now - timedelta(hours=1)
    collection = database.otp_rate_limits
    for _ in range(5):
        rate = await collection.find_one({"mobile": mobile})
        if rate is None:
            try:
                await collection.insert_one(
                    {"mobile": mobile, "last_sent_at": now, "send_times": [now]}
                )
                return
            except DuplicateKeyError:
                continue
        if rate["last_sent_at"] > cooldown_cutoff:
            raise HTTPException(
                status_code=429,
                detail={
                    "code": "OTP_RESEND_COOLDOWN",
                    "message": "Please wait before requesting another OTP.",
                },
            )
        recent_sends = [
            sent_at for sent_at in rate["send_times"] if sent_at >= hourly_cutoff
        ]
        if len(recent_sends) >= settings.otp_hourly_limit:
            raise HTTPException(
                status_code=429,
                detail={
                    "code": "OTP_HOURLY_LIMIT",
                    "message": "OTP request limit reached. Try again later.",
                },
            )
        result = await collection.update_one(
            {
                "_id": rate["_id"],
                "last_sent_at": rate["last_sent_at"],
                "send_times": rate["send_times"],
            },
            {"$set": {"last_sent_at": now, "send_times": [*recent_sends, now]}},
        )
        if result.modified_count == 1:
            return
    raise HTTPException(
        status_code=429,
        detail={"code": "OTP_RATE_LIMIT_BUSY", "message": "Could not reserve an OTP send. Try again."},
    )


async def request_otp(database: AsyncDatabase, mobile: str) -> dict:
    settings = get_settings()
    normalized_mobile = normalize_indian_mobile(mobile)
    now = datetime.now(timezone.utc)
    collection = database.otp_challenges
    await _reserve_otp_send(database, normalized_mobile, now)
    challenge_id = ObjectId()
    code = f"{secrets.randbelow(1_000_000):06d}"
    expires_at = now + timedelta(minutes=settings.otp_expire_minutes)
    await collection.insert_one(
        {
            "_id": challenge_id,
            "mobile": normalized_mobile,
            "code_hash": _keyed_otp_hash(
                normalized_mobile,
                challenge_id,
                code,
                settings.otp_pepper.get_secret_value(),
            ),
            "created_at": now,
            "expires_at": expires_at,
            "attempts": 0,
            "consumed_at": None,
        }
    )
    send_console_otp(normalized_mobile, code)
    return {
        "message": "Demo OTP generated. Check the backend console sender.",
        "expires_at": expires_at,
    }


async def verify_otp(database: AsyncDatabase, mobile: str, code: str) -> dict:
    settings = get_settings()
    normalized_mobile = normalize_indian_mobile(mobile)
    collection = database.otp_challenges
    challenge = await collection.find_one(
        {"mobile": normalized_mobile}, sort=[("created_at", -1)]
    )
    if challenge is None:
        raise HTTPException(
            status_code=400,
            detail={"code": "OTP_NOT_FOUND", "message": "Request a new OTP before verifying."},
        )
    now = datetime.now(timezone.utc)
    if challenge.get("consumed_at") is not None:
        raise HTTPException(
            status_code=409,
            detail={"code": "OTP_ALREADY_USED", "message": "This OTP has already been used."},
        )
    if challenge["expires_at"] <= now:
        raise HTTPException(
            status_code=400,
            detail={"code": "OTP_EXPIRED", "message": "This OTP has expired. Request a new one."},
        )
    if challenge["attempts"] >= settings.otp_max_attempts:
        raise HTTPException(
            status_code=429,
            detail={"code": "OTP_ATTEMPTS_EXCEEDED", "message": "Too many incorrect OTP attempts."},
        )

    expected_hash = _keyed_otp_hash(
        normalized_mobile,
        challenge["_id"],
        code,
        settings.otp_pepper.get_secret_value(),
    )
    is_valid = hmac.compare_digest(challenge["code_hash"], expected_hash)
    query = {
        "_id": challenge["_id"],
        "consumed_at": None,
        "attempts": {"$lt": settings.otp_max_attempts},
        "expires_at": {"$gt": now},
    }
    update: dict = {"$inc": {"attempts": 1}}
    if is_valid:
        update["$set"] = {"consumed_at": now, "verified_at": now}
    result = await collection.update_one(query, update)
    if result.modified_count != 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "OTP_ALREADY_USED", "message": "This OTP is no longer active."},
        )
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail={"code": "OTP_INVALID", "message": "The OTP is incorrect."},
        )
    await database.farmers.update_one(
        {"mobile": normalized_mobile}, {"$set": {"mobile_verified_at": now}}
    )
    farmer = await database.farmers.find_one({"mobile": normalized_mobile})
    if farmer is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "FARMER_NOT_FOUND",
                "message": "No farmer is registered with this mobile number.",
            },
        )
    return {
        "verified": True,
        "mobile": normalized_mobile,
        "verified_at": now,
        "access_token": create_access_token(str(farmer["_id"]), "farmer"),
        "user": {
            "id": str(farmer["_id"]),
            "name": farmer["name"],
            "role": "farmer",
        },
    }
