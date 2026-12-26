import asyncio

import httpx
from bson import ObjectId

from app.core.config import Settings
from app.core.database import get_database
from app.core.security import create_access_token
import app.core.security as security
from app.main import app


class Users:
    def __init__(self) -> None:
        self.documents: dict[ObjectId, dict] = {}

    async def find_one(self, query: dict) -> dict | None:
        return self.documents.get(query["_id"])


class TravelTimes:
    async def update_one(self, query: dict, update: dict, upsert: bool) -> None:
        self.document = update["$set"]


class FakeDatabase:
    def __init__(self) -> None:
        self.users = Users()
        self.village_travel_times = TravelTimes()


def test_resource_routes_require_login_and_travel_configuration_is_admin_only(
    monkeypatch,
) -> None:
    database = FakeDatabase()
    admin_id = ObjectId()
    staff_id = ObjectId()
    database.users.documents = {
        admin_id: {
            "_id": admin_id,
            "name": "Admin",
            "phone": "9876543210",
            "role": "admin",
            "is_active": True,
        },
        staff_id: {
            "_id": staff_id,
            "name": "Staff",
            "phone": "9876543211",
            "role": "staff",
            "is_active": True,
        },
    }
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: Settings(_env_file=None, jwt_secret="a" * 40),
    )
    app.dependency_overrides[get_database] = lambda: database

    async def make_requests() -> tuple[httpx.Response, httpx.Response, httpx.Response]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            anonymous = await client.get("/api/v1/machines")
            staff_token = create_access_token(str(staff_id), "staff")
            staff_update = await client.put(
                "/api/v1/village-travel-times/Rau/Sanwer",
                headers={"Authorization": f"Bearer {staff_token}"},
                json={"travel_minutes": 25},
            )
            staff_override = await client.post(
                f"/api/v1/scheduling/queue/{ObjectId()}/override",
                headers={"Authorization": f"Bearer {staff_token}"},
                json={"reason": "Urgent booking"},
            )
            admin_token = create_access_token(str(admin_id), "admin")
            admin_update = await client.put(
                "/api/v1/village-travel-times/Rau/Sanwer",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={"travel_minutes": 25},
            )
            return anonymous, staff_update, staff_override, admin_update

    try:
        anonymous, staff_update, staff_override, admin_update = asyncio.run(make_requests())
    finally:
        app.dependency_overrides.pop(get_database, None)

    assert anonymous.status_code == 401
    assert staff_update.status_code == 403
    assert staff_override.status_code == 403
    assert admin_update.status_code == 200
    assert admin_update.json()["travel_minutes"] == 25
