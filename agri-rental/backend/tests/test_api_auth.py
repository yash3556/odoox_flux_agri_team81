import asyncio

import httpx
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.core.database import get_database
from app.core.security import create_access_token, hash_password
from app.core.config import Settings
import app.core.security as security
from app.main import app


class Collection:
    def __init__(self, documents: list[dict] | None = None) -> None:
        self.documents = documents or []

    async def find_one(self, query: dict, projection: dict | None = None) -> dict | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

    async def insert_one(self, document: dict):
        if "mobile" in document and any(
            saved.get("mobile") == document["mobile"] for saved in self.documents
        ):
            raise DuplicateKeyError("duplicate mobile")
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()


class FakeDatabase:
    def __init__(self) -> None:
        self.users = Collection(
            [
                {
                    "_id": ObjectId(),
                    "name": "Demo Staff",
                    "phone": "9876543210",
                    "password_hash": hash_password("demo-password"),
                    "role": "staff",
                    "is_active": True,
                }
            ]
        )
        self.farmers = Collection()
        self.notification_outbox = Collection()


def test_farmer_endpoints_require_login_and_accept_staff_token(monkeypatch) -> None:
    database = FakeDatabase()
    app.dependency_overrides[get_database] = lambda: database
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: Settings(_env_file=None, jwt_secret="a" * 40),
    )

    async def make_requests() -> tuple[
        httpx.Response, httpx.Response, httpx.Response, httpx.Response
    ]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            anonymous = await client.post(
                "/api/v1/farmers",
                json={
                    "name": "Ramesh",
                    "mobile": "9876543210",
                    "village": "Rau",
                    "district": "Indore",
                },
            )
            login = await client.post(
                "/api/v1/auth/login",
                json={"phone": "+91 98765 43210", "password": "demo-password"},
            )
            created = await client.post(
                "/api/v1/farmers",
                headers={"Authorization": f"Bearer {login.json()['access_token']}"},
                json={
                    "name": "Ramesh",
                    "mobile": "9876543210",
                    "village": "Rau",
                    "district": "Indore",
                },
            )
            duplicate = await client.post(
                "/api/v1/farmers",
                headers={"Authorization": f"Bearer {login.json()['access_token']}"},
                json={
                    "name": "Duplicate Farmer",
                    "mobile": "09876543210",
                    "village": "Rau",
                    "district": "Indore",
                },
            )
            return anonymous, login, created, duplicate

    try:
        anonymous, login, created, duplicate = asyncio.run(make_requests())
    finally:
        app.dependency_overrides.pop(get_database, None)

    assert anonymous.status_code == 401
    assert login.status_code == 200
    assert created.status_code == 201
    assert created.json()["mobile"] == "9876543210"
    assert duplicate.status_code == 409


def test_farmer_token_restores_farmer_current_user(monkeypatch) -> None:
    farmer_id = ObjectId()
    database = FakeDatabase()
    database.farmers.documents.append(
        {
            "_id": farmer_id,
            "name": "Farmer",
            "mobile": "9876543210",
        }
    )
    app.dependency_overrides[get_database] = lambda: database
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: Settings(_env_file=None, jwt_secret="a" * 40),
    )

    async def make_request() -> httpx.Response:
        token = create_access_token(str(farmer_id), "farmer")
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            return await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {token}"},
            )

    try:
        response = asyncio.run(make_request())
    finally:
        app.dependency_overrides.pop(get_database, None)

    assert response.status_code == 200
    assert response.json()["role"] == "farmer"
    assert response.json()["phone"] == "9876543210"
