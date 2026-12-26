from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.core.audit import log_audit
from app.core.permissions import CurrentUser
from app.modules.settings.schemas import BusinessSettingsUpdate, ServiceRateConfig

SETTINGS_ID = "dharti-business-settings"

DEFAULT_RATES = [
    {"rental_type": "tractor_rotavator", "label": "Tractor + Rotavator", "rate_paise": 100_000, "rate_basis": "per_hour", "deposit_paise": 0, "is_active": True},
    {"rental_type": "seed_drill", "label": "Seed Drill", "rate_paise": 90_000, "rate_basis": "per_acre", "deposit_paise": 0, "is_active": True},
    {"rental_type": "combine_harvester", "label": "Combine Harvester", "rate_paise": 200_000, "rate_basis": "per_acre", "deposit_paise": 0, "is_active": True},
    {"rental_type": "straw_reaper", "label": "Straw Reaper", "rate_paise": 150_000, "rate_basis": "per_acre", "deposit_paise": 0, "is_active": True},
    {"rental_type": "small_tool", "label": "Small Tools", "rate_paise": 30_000, "rate_basis": "per_day", "deposit_paise": 50_000, "is_active": True},
]

DEFAULT_SETTINGS = {
    "business_name": "Dharti Agri Rentals",
    "phone": "",
    "address": "Near Indore, Madhya Pradesh",
    "gst_number": "",
    "tax_percent": 0.0,
    "rainfall_threshold_mm": 100.0,
    "invoice_prefix": "DAR",
    "group_discount_percent": 5.0,
}


async def get_settings_doc(database: AsyncDatabase) -> dict:
    doc = await database.app_settings.find_one({"_id": SETTINGS_ID})
    if doc is None:
        return {**DEFAULT_SETTINGS, "updated_at": None}
    return {**DEFAULT_SETTINGS, **{k: v for k, v in doc.items() if k != "_id"}}


async def update_settings_doc(database: AsyncDatabase, payload: BusinessSettingsUpdate, actor: CurrentUser) -> dict:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE", "message": "Provide at least one setting change."})
    now = datetime.now(timezone.utc)
    changes["updated_at"] = now
    await database.app_settings.update_one({"_id": SETTINGS_ID}, {"$set": changes, "$setOnInsert": {k: v for k, v in DEFAULT_SETTINGS.items() if k not in changes}}, upsert=True)
    await log_audit(database, "settings.updated", "settings", "Updated business settings", SETTINGS_ID, actor, {k: str(v) for k, v in changes.items() if k != "updated_at"})
    return await get_settings_doc(database)


async def list_service_rates(database: AsyncDatabase) -> list[dict]:
    docs = await database.service_rates.find({}).sort("rental_type", 1).to_list(length=50)
    if not docs:
        return list(DEFAULT_RATES)
    by_type = {doc["rental_type"]: {k: v for k, v in doc.items() if k != "_id"} for doc in docs}
    for default in DEFAULT_RATES:
        by_type.setdefault(default["rental_type"], dict(default))
    return sorted(by_type.values(), key=lambda item: item["rental_type"])


async def upsert_service_rate(database: AsyncDatabase, payload: ServiceRateConfig, actor: CurrentUser) -> dict:
    doc = payload.model_dump()
    doc["updated_at"] = datetime.now(timezone.utc)
    await database.service_rates.update_one({"rental_type": payload.rental_type}, {"$set": doc}, upsert=True)
    await log_audit(database, "rate.updated", "service_rate", f"Updated rate for {payload.label} to ₹{payload.rate_paise / 100:.2f}/{payload.rate_basis}", payload.rental_type, actor, {"rate_paise": payload.rate_paise, "rate_basis": payload.rate_basis})
    doc.pop("_id", None)
    return doc


async def get_configured_rate(database: AsyncDatabase, rental_type: str) -> tuple[int | None, str | None, str]:
    doc = await database.service_rates.find_one({"rental_type": rental_type, "is_active": True})
    if doc is not None:
        return int(doc["rate_paise"]), doc["rate_basis"], "configured_rate"
    default = next((item for item in DEFAULT_RATES if item["rental_type"] == rental_type), None)
    if default is not None:
        return int(default["rate_paise"]), default["rate_basis"], "default_rate"
    return None, None, "not_configured"


async def get_rainfall_threshold(database: AsyncDatabase) -> float:
    settings = await get_settings_doc(database)
    return float(settings.get("rainfall_threshold_mm", 100.0))
