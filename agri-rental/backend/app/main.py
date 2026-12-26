from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import router as audit_router
from app.core.config import Settings, get_settings
from app.core.database import create_indexes
from app.core.security import hash_password
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.router import router as auth_router
from app.modules.billing.router import router as billing_router
from app.modules.billing.public_router import router as billing_public_router
from app.modules.bookings.router import router as bookings_router
from app.modules.documents.router import router as documents_router
from app.modules.fields.router import router as fields_router
from app.modules.farmers.router import router as farmers_router
from app.modules.finance.router import router as finance_router
from app.modules.fuel.router import router as fuel_router
from app.modules.incidents.router import router as incidents_router
from app.modules.jobs.router import router as jobs_router
from app.modules.maintenance.router import router as maintenance_router
from app.modules.notifications.router import router as notifications_router
from app.modules.machines.router import router as machines_router
from app.modules.operators.router import router as operators_router
from app.modules.scheduling.router import router as scheduling_router
from app.modules.scheduling.router import travel_router
from app.modules.settings.router import router as settings_router
from app.modules.subsidies.router import router as subsidies_router
from app.modules.tools.router import router as tools_router
from app.modules.users.router import router as users_router
from app.modules.villages.router import router as villages_router
from app.utils.phone import normalize_indian_mobile


async def bootstrap_staff_users(database: AsyncDatabase, settings: Settings) -> None:
    credentials = (
        ("admin", settings.bootstrap_admin_phone, settings.bootstrap_admin_password),
        ("staff", settings.bootstrap_staff_phone, settings.bootstrap_staff_password),
        ("owner", settings.bootstrap_owner_phone, settings.bootstrap_owner_password),
        ("operator", settings.bootstrap_operator_phone, settings.bootstrap_operator_password),
    )
    for role, phone, password in credentials:
        normalized_input = phone.strip() if phone else ""
        password_value = password.get_secret_value() if password else ""
        if not normalized_input and not password_value:
            continue
        if not normalized_input or not password_value:
            raise ValueError(f"Both bootstrap phone and password are required for {role}")
        normalized_phone = normalize_indian_mobile(normalized_input)
        await database.users.update_one(
            {"phone": normalized_phone},
            {
                "$setOnInsert": {
                    "name": f"Dharti {role.title()}",
                    "phone": normalized_phone,
                    "password_hash": hash_password(password_value),
                    "role": role,
                    "is_active": True,
                }
            },
            upsert=True,
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri, tz_aware=True)
    try:
        await client.admin.command("ping")
        database = client[settings.mongodb_database]
        await create_indexes(database)
        await bootstrap_staff_users(database, settings)
        app.state.mongo_client = client
        app.state.database = database
        yield
    finally:
        await client.close()


_settings = get_settings()
app = FastAPI(title=_settings.app_name, lifespan=lifespan)
_origins = [o.strip() for o in _settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router, prefix=_settings.api_v1_prefix)
app.include_router(users_router, prefix=_settings.api_v1_prefix)
app.include_router(audit_router, prefix=_settings.api_v1_prefix)
app.include_router(villages_router, prefix=_settings.api_v1_prefix)
app.include_router(settings_router, prefix=_settings.api_v1_prefix)
app.include_router(farmers_router, prefix=_settings.api_v1_prefix)
app.include_router(fields_router, prefix=_settings.api_v1_prefix)
app.include_router(bookings_router, prefix=_settings.api_v1_prefix)
app.include_router(jobs_router, prefix=_settings.api_v1_prefix)
app.include_router(billing_router, prefix=_settings.api_v1_prefix)
app.include_router(billing_public_router, prefix=_settings.api_v1_prefix)
app.include_router(fuel_router, prefix=_settings.api_v1_prefix)
app.include_router(notifications_router, prefix=_settings.api_v1_prefix)
app.include_router(documents_router, prefix=_settings.api_v1_prefix)
app.include_router(machines_router, prefix=_settings.api_v1_prefix)
app.include_router(operators_router, prefix=_settings.api_v1_prefix)
app.include_router(scheduling_router, prefix=_settings.api_v1_prefix)
app.include_router(travel_router, prefix=_settings.api_v1_prefix)
app.include_router(subsidies_router, prefix=_settings.api_v1_prefix)
app.include_router(finance_router, prefix=_settings.api_v1_prefix)
app.include_router(tools_router, prefix=_settings.api_v1_prefix)
app.include_router(maintenance_router, prefix=_settings.api_v1_prefix)
app.include_router(incidents_router, prefix=_settings.api_v1_prefix)
app.include_router(analytics_router, prefix=_settings.api_v1_prefix)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}