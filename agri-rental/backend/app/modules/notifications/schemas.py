from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class OutboxNotification(BaseModel):
    id: str
    event_type: Literal[
        "registration", "request_received", "missed_call", "booking_rescheduled"
    ]
    recipient_mobile: str | None
    language: Literal["hi"]
    channel: Literal["whatsapp_click_to_chat"]
    message: str
    whatsapp_url: str | None
    delivery_status: Literal["ready_for_preview", "missing_recipient"]
    related_entity_type: Literal["farmer", "booking_request"]
    related_entity_id: str
    created_at: datetime
