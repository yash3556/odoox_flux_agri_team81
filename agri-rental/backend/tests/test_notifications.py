import asyncio
from urllib.parse import parse_qs, urlparse

from app.modules.notifications.service import enqueue_notification


class OutboxCollection:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def insert_one(self, document: dict):
        stored = {**document, "_id": "outbox-id"}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()


class FakeDatabase:
    def __init__(self) -> None:
        self.notification_outbox = OutboxCollection()


def test_registration_notification_is_hindi_and_has_whatsapp_preview_link() -> None:
    database = FakeDatabase()

    notification = asyncio.run(
        enqueue_notification(
            database,
            "registration",
            "+91 98765 43210",
            "Ramesh",
            "farmer",
            "farmer-id",
        )
    )

    assert notification["language"] == "hi"
    assert notification["delivery_status"] == "ready_for_preview"
    assert notification["recipient_mobile"] == "9876543210"
    assert "पंजीकरण" in notification["message"]
    query = parse_qs(urlparse(notification["whatsapp_url"]).query)
    assert query["text"] == [notification["message"]]
    assert notification["related_entity_type"] == "farmer"


def test_missed_call_without_number_is_retained_without_claiming_delivery() -> None:
    database = FakeDatabase()

    notification = asyncio.run(
        enqueue_notification(
            database,
            "missed_call",
            None,
            None,
            "booking_request",
            "request-id",
        )
    )

    assert notification["delivery_status"] == "missing_recipient"
    assert notification["recipient_mobile"] is None
    assert notification["whatsapp_url"] is None
    assert len(database.notification_outbox.documents) == 1


def test_request_preview_includes_machine_and_requested_date() -> None:
    database = FakeDatabase()

    notification = asyncio.run(
        enqueue_notification(
            database,
            "request_received",
            "9876543210",
            "Ramesh",
            "booking_request",
            "request-id",
            "seed_drill",
            "2027-06-10",
        )
    )

    assert "सीड ड्रिल" in notification["message"]
    assert "10/06/2027" in notification["message"]
    assert "पक्का न मानें" in notification["message"]


def test_incomplete_request_preview_marks_missing_machine_and_date() -> None:
    database = FakeDatabase()

    notification = asyncio.run(
        enqueue_notification(
            database,
            "request_received",
            None,
            None,
            "booking_request",
            "request-id",
        )
    )

    assert "अभी नहीं बताया गया" in notification["message"]
    assert "अभी तय नहीं" in notification["message"]
