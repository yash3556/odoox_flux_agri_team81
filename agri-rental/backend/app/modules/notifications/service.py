from datetime import date, datetime, timezone
from urllib.parse import quote

from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.utils.phone import normalize_indian_mobile

HINDI_TEMPLATES = {
    "registration": "नमस्ते {name} जी, धरती एग्री रेंटल्स में आपका किसान पंजीकरण हो गया है।",
    "request_received": (
        "नमस्ते {name} जी, {machine} मशीन के लिए आपका अनुरोध {requested_date} को "
        "प्राप्त हुआ है (संदर्भ {reference})। "
        "मशीन आवंटित होने और पुष्टि किए जाने तक इसे पक्का न मानें।"
    ),
    "missed_call": (
        "नमस्ते {name} जी, धरती एग्री रेंटल्स को आपकी मिस्ड कॉल मिली है। "
        "मशीन: {machine}; तारीख: {requested_date}। "
        "कृपया अपनी मशीन की जरूरत बताने के लिए हमें WhatsApp पर संदेश भेजें।"
    ),
}

HINDI_MACHINE_LABELS = {
    "tractor_rotavator": "ट्रैक्टर + रोटावेटर",
    "seed_drill": "सीड ड्रिल",
    "combine_harvester": "कंबाइन हार्वेस्टर",
    "small_tool": "छोटे उपकरण",
}


def _whatsapp_link(mobile: str, message: str) -> str:
    return f"https://wa.me/91{mobile}?text={quote(message, safe='')}"


def _format_requested_date(value: date | str | None) -> str:
    if value is None:
        return "अभी तय नहीं"
    requested_date = date.fromisoformat(value) if isinstance(value, str) else value
    return requested_date.strftime("%d/%m/%Y")


async def enqueue_notification(
    database: AsyncDatabase,
    event_type: str,
    recipient_mobile: str | None,
    name: str | None,
    related_entity_type: str,
    related_entity_id: str,
    machine_type: str | None = None,
    requested_date: date | str | None = None,
) -> dict:
    normalized_mobile = normalize_indian_mobile(recipient_mobile) if recipient_mobile else None
    display_name = name or "किसान"
    reference = related_entity_id[:8]
    message = HINDI_TEMPLATES[event_type].format(
        name=display_name,
        reference=reference,
        machine=HINDI_MACHINE_LABELS.get(machine_type, "अभी नहीं बताया गया"),
        requested_date=_format_requested_date(requested_date),
    )
    document = {
        "event_type": event_type,
        "recipient_mobile": normalized_mobile,
        "language": "hi",
        "channel": "whatsapp_click_to_chat",
        "message": message,
        "whatsapp_url": _whatsapp_link(normalized_mobile, message) if normalized_mobile else None,
        "delivery_status": "ready_for_preview" if normalized_mobile else "missing_recipient",
        "related_entity_type": related_entity_type,
        "related_entity_id": related_entity_id,
        "created_at": datetime.now(timezone.utc),
    }
    result = await database.notification_outbox.insert_one(document)
    document["_id"] = result.inserted_id
    return serialize_document(document)


async def list_outbox(
    database: AsyncDatabase,
    delivery_status: str | None,
    page: int,
    page_size: int,
) -> list[dict]:
    query = {"delivery_status": delivery_status} if delivery_status else {}
    cursor = (
        database.notification_outbox.find(query)
        .sort("created_at", -1)
        .skip((page - 1) * page_size)
        .limit(page_size)
    )
    documents = await cursor.to_list(length=page_size)
    return [serialize_document(document) for document in documents]
