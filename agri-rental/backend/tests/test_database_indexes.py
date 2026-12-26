import asyncio

from app.core.database import create_indexes


class IndexCollection:
    def __init__(self) -> None:
        self.created: list[tuple[list, dict]] = []

    async def create_index(self, keys: list, **options) -> None:
        self.created.append((keys, options))


class FakeDatabase:
    def __init__(self) -> None:
        for collection_name in (
            "users",
            "farmers",
            "fields",
            "district_conversions",
            "booking_requests",
            "notification_outbox",
            "otp_challenges",
            "otp_rate_limits",
            "documents",
            "machines",
            "operators",
            "operator_leaves",
            "village_travel_times",
            "rainfall_records",
            "jobs",
            "bills",
            "fuel_refills",
            "audit_logs",
            "villages",
            "service_rates",
            "payments",
            "invoice_links",
            "gateway_orders",
            "subsidy_schemes",
            "subsidy_applications",
            "tools",
            "tool_checkouts",
            "maintenance_records",
            "incidents",
            "expenses",
            "operator_attendance",
            "operator_wages",
            "loans",
        ):
            setattr(self, collection_name, IndexCollection())


def test_startup_creates_unique_and_lookup_indexes() -> None:
    database = FakeDatabase()
    asyncio.run(create_indexes(database))

    assert any(
        options.get("unique") is True and options["name"] == "farmers_mobile_unique"
        for _, options in database.farmers.created
    )
    assert any(
        options.get("unique") is True and options["name"] == "district_conversion_unique"
        for _, options in database.district_conversions.created
    )
    assert any(
        options.get("expireAfterSeconds") == 172800
        for _, options in database.otp_challenges.created
    )
    assert any(
        options["name"] == "documents_review_queue"
        for _, options in database.documents.created
    )
    assert any(
        options.get("unique") is True and options["name"] == "machines_code_unique"
        for _, options in database.machines.created
    )
    assert any(
        options.get("unique") is True and options["name"] == "operators_code_unique"
        for _, options in database.operators.created
    )
    assert any(
        options.get("unique") is True
        and options["name"] == "village_travel_pair_unique"
        for _, options in database.village_travel_times.created
    )
    assert any(
        options.get("unique") is True and options["name"] == "jobs_reservation_unique"
        for _, options in database.jobs.created
    )
    assert any(
        options.get("unique") is True and options["name"] == "bills_job_unique"
        for _, options in database.bills.created
    )
    assert any(
        options["name"] == "fuel_machine_refilled"
        for _, options in database.fuel_refills.created
    )
