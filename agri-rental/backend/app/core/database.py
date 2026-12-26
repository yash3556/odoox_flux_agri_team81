from typing import Any

from fastapi import Request
from pymongo import ASCENDING
from pymongo.asynchronous.database import AsyncDatabase


def get_database(request: Request) -> AsyncDatabase:
    database = getattr(request.app.state, "database", None)
    if database is None:
        raise RuntimeError("Database is not initialized")
    return database


async def create_indexes(database: AsyncDatabase) -> None:
    await database.users.create_index([("phone", ASCENDING)], unique=True, name="users_phone_unique")
    await database.farmers.create_index(
        [("mobile", ASCENDING)], unique=True, name="farmers_mobile_unique"
    )
    await database.farmers.create_index([("village", ASCENDING)], name="farmers_village")
    await database.fields.create_index([("farmer_id", ASCENDING)], name="fields_farmer")
    await database.district_conversions.create_index(
        [("district_key", ASCENDING)], unique=True, name="district_conversion_unique"
    )
    await database.booking_requests.create_index(
        [("farmer_id", ASCENDING), ("created_at", -1)], name="requests_farmer_history"
    )
    await database.booking_requests.create_index(
        [("status", ASCENDING), ("created_at", ASCENDING)], name="requests_intake_queue"
    )
    await database.booking_requests.create_index(
        [("group_booking_id", ASCENDING), ("created_at", ASCENDING)],
        name="requests_group_members",
    )
    await database.notification_outbox.create_index(
        [("created_at", -1)], name="notification_outbox_created"
    )
    await database.notification_outbox.create_index(
        [("recipient_mobile", ASCENDING), ("created_at", -1)],
        name="notification_outbox_recipient",
    )
    await database.otp_challenges.create_index(
        [("mobile", ASCENDING), ("created_at", -1)], name="otp_mobile_created"
    )
    await database.otp_challenges.create_index(
        [("created_at", ASCENDING)], expireAfterSeconds=172800, name="otp_created_ttl"
    )
    await database.otp_rate_limits.create_index(
        [("mobile", ASCENDING)], unique=True, name="otp_rate_mobile_unique"
    )
    await database.otp_rate_limits.create_index(
        [("last_sent_at", ASCENDING)], expireAfterSeconds=172800, name="otp_rate_ttl"
    )
    await database.documents.create_index(
        [("farmer_id", ASCENDING), ("uploaded_at", -1)], name="documents_farmer_history"
    )
    await database.documents.create_index(
        [("status", ASCENDING), ("uploaded_at", -1)], name="documents_review_queue"
    )
    await database.machines.create_index(
        [("code", ASCENDING)], unique=True, name="machines_code_unique"
    )
    await database.machines.create_index(
        [("machine_type", ASCENDING), ("is_active", ASCENDING)],
        name="machines_type_active",
    )
    await database.operators.create_index(
        [("employee_code", ASCENDING)], unique=True, name="operators_code_unique"
    )
    await database.operators.create_index(
        [("is_active", ASCENDING), ("employee_code", ASCENDING)],
        name="operators_active_code",
    )
    await database.operator_leaves.create_index(
        [("operator_id", ASCENDING), ("starts_at", ASCENDING)],
        name="operator_leaves_calendar",
    )
    await database.village_travel_times.create_index(
        [("from_key", ASCENDING), ("to_key", ASCENDING)],
        unique=True,
        name="village_travel_pair_unique",
    )
    await database.rainfall_records.create_index(
        [("village_key", ASCENDING), ("day", ASCENDING)],
        unique=True,
        name="rainfall_village_day_unique",
    )
    await database.rainfall_records.create_index(
        [("day", ASCENDING), ("village_key", ASCENDING)],
        name="rainfall_day_village",
    )
    await database.jobs.create_index(
        [("reservation_id", ASCENDING)],
        unique=True,
        name="jobs_reservation_unique",
    )
    await database.jobs.create_index(
        [("operator_id", ASCENDING), ("status", ASCENDING)],
        name="jobs_operator_status",
    )
    await database.jobs.create_index(
        [("scheduled_starts_at", ASCENDING)],
        name="jobs_scheduled_start",
    )
    await database.bills.create_index(
        [("job_id", ASCENDING)], unique=True, name="bills_job_unique"
    )
    await database.bills.create_index(
        [("farmer_id", ASCENDING), ("created_at", -1)],
        name="bills_farmer_created",
    )
    await database.fuel_refills.create_index(
        [("machine_id", ASCENDING), ("refilled_at", -1)],
        name="fuel_machine_refilled",
    )
    await database.fuel_refills.create_index(
        [("job_id", ASCENDING), ("refilled_at", -1)],
        name="fuel_job_refilled",
    )


def serialize_document(document: dict[str, Any]) -> dict[str, Any]:
    result = dict(document)
    identifier = result.pop("_id", None)
    if identifier is not None:
        result["id"] = str(identifier)
    return result