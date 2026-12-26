import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

import app.modules.auth.otp_service as otp_service
from app.core.config import Settings
from app.modules.auth.otp_service import request_otp, verify_otp


class OtpCollection:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def count_documents(self, query: dict) -> int:
        cutoff = query["created_at"]["$gte"]
        return sum(
            document["mobile"] == query["mobile"] and document["created_at"] >= cutoff
            for document in self.documents
        )

    async def find_one(self, query: dict, sort: list | None = None) -> dict | None:
        matches = [
            document
            for document in self.documents
            if all(document.get(key) == value for key, value in query.items())
        ]
        if sort:
            matches.sort(key=lambda document: document[sort[0][0]], reverse=sort[0][1] < 0)
        return matches[0] if matches else None

    async def insert_one(self, document: dict) -> None:
        self.documents.append(dict(document))

    async def update_one(self, query: dict, update: dict):
        document = await self.find_one({"_id": query["_id"]})
        if document is None or document.get("consumed_at") is not None:
            return type("UpdateResult", (), {"modified_count": 0})()
        if document["attempts"] >= query["attempts"]["$lt"]:
            return type("UpdateResult", (), {"modified_count": 0})()
        if document["expires_at"] <= query["expires_at"]["$gt"]:
            return type("UpdateResult", (), {"modified_count": 0})()
        document["attempts"] += update["$inc"]["attempts"]
        document.update(update.get("$set", {}))
        return type("UpdateResult", (), {"modified_count": 1})()


class FarmerCollection:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def find_one(self, query: dict) -> dict | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

    async def update_one(self, query: dict, update: dict) -> None:
        document = await self.find_one(query)
        if document is not None:
            document.update(update["$set"])


class RateLimitCollection:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def find_one(self, query: dict) -> dict | None:
        return next(
            (document for document in self.documents if document["mobile"] == query["mobile"]),
            None,
        )

    async def insert_one(self, document: dict) -> None:
        from pymongo.errors import DuplicateKeyError

        if await self.find_one({"mobile": document["mobile"]}):
            raise DuplicateKeyError("unique mobile")
        self.documents.append({**document, "_id": document.get("_id", document["mobile"])})

    async def update_one(self, query: dict, update: dict):
        document = next(
            (
                item
                for item in self.documents
                if all(item.get(key) == value for key, value in query.items())
            ),
            None,
        )
        if document is None:
            return type("UpdateResult", (), {"modified_count": 0})()
        document.update(update["$set"])
        return type("UpdateResult", (), {"modified_count": 1})()


class FakeDatabase:
    def __init__(self) -> None:
        self.otp_challenges = OtpCollection()
        self.otp_rate_limits = RateLimitCollection()
        self.farmers = FarmerCollection()


def test_otp_is_stored_as_keyed_hash_and_correct_code_is_single_use(monkeypatch) -> None:
    database = FakeDatabase()
    database.farmers.documents.append(
        {"_id": "farmer-id", "mobile": "9876543210", "name": "Ramesh Patel"}
    )
    sent: dict[str, str] = {}
    monkeypatch.setattr(
        otp_service,
        "send_console_otp",
        lambda mobile, code: sent.update(mobile=mobile, code=code),
    )
    response = asyncio.run(request_otp(database, "+91 98765 43210"))

    challenge = database.otp_challenges.documents[0]
    assert challenge["mobile"] == "9876543210"
    assert challenge["code_hash"] != sent["code"]
    assert "code" not in challenge
    assert "code" not in response
    assert (challenge["expires_at"] - challenge["created_at"]).total_seconds() == 300

    verified = asyncio.run(verify_otp(database, "09876543210", sent["code"]))
    assert verified["verified"] is True
    assert verified["mobile"] == "9876543210"
    with pytest.raises(HTTPException) as error:
        asyncio.run(verify_otp(database, "9876543210", sent["code"]))
    assert error.value.detail["code"] == "OTP_ALREADY_USED"


def test_fifth_incorrect_attempt_blocks_further_verification(monkeypatch) -> None:
    database = FakeDatabase()
    sent: dict[str, str] = {}
    monkeypatch.setattr(
        otp_service,
        "send_console_otp",
        lambda mobile, code: sent.update(mobile=mobile, code=code),
    )
    monkeypatch.setattr(otp_service.secrets, "randbelow", lambda _: 123456)
    asyncio.run(request_otp(database, "9876543210"))

    for _ in range(5):
        with pytest.raises(HTTPException) as error:
            asyncio.run(verify_otp(database, "9876543210", "000000"))
        assert error.value.detail["code"] == "OTP_INVALID"

    with pytest.raises(HTTPException) as blocked:
        asyncio.run(verify_otp(database, "9876543210", sent["code"]))
    assert blocked.value.status_code == 429
    assert blocked.value.detail["code"] == "OTP_ATTEMPTS_EXCEEDED"


def test_otp_request_hourly_cap_is_enforced(monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(
        otp_service,
        "get_settings",
        lambda: Settings(otp_hourly_limit=2, otp_resend_cooldown_seconds=0),
    )
    monkeypatch.setattr(otp_service, "send_console_otp", lambda mobile, code: None)

    asyncio.run(request_otp(database, "9876543210"))
    asyncio.run(request_otp(database, "9876543210"))
    with pytest.raises(HTTPException) as error:
        asyncio.run(request_otp(database, "9876543210"))
    assert error.value.status_code == 429
    assert error.value.detail["code"] == "OTP_HOURLY_LIMIT"


def test_otp_resend_cooldown_is_enforced(monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(
        otp_service,
        "get_settings",
        lambda: Settings(otp_resend_cooldown_seconds=60),
    )
    monkeypatch.setattr(otp_service, "send_console_otp", lambda mobile, code: None)
    asyncio.run(request_otp(database, "9876543210"))

    with pytest.raises(HTTPException) as error:
        asyncio.run(request_otp(database, "9876543210"))
    assert error.value.status_code == 429
    assert error.value.detail["code"] == "OTP_RESEND_COOLDOWN"


def test_expired_otp_is_rejected(monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(otp_service, "send_console_otp", lambda mobile, code: None)
    asyncio.run(request_otp(database, "9876543210"))
    database.otp_challenges.documents[0]["expires_at"] = datetime.now(
        timezone.utc
    ) - timedelta(seconds=1)

    with pytest.raises(HTTPException) as error:
        asyncio.run(verify_otp(database, "9876543210", "123456"))

    assert error.value.detail["code"] == "OTP_EXPIRED"
