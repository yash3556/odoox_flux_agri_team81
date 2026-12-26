import asyncio
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from app.modules.scheduling.queue_service import list_queue, override_queue_position
from scheduling_test_utils import SchedulingDatabase, add_booking


def test_queue_uses_fcfs_and_admin_override_records_reason_history() -> None:
    database = SchedulingDatabase()
    now = datetime.now(timezone.utc)
    first_id = add_booking(database, now - timedelta(minutes=5))
    second_id = add_booking(database, now)

    queue = asyncio.run(list_queue(database))
    assert [entry["request"]["id"] for entry in queue] == [
        str(first_id),
        str(second_id),
    ]
    assert [entry["position"] for entry in queue] == [1, 2]

    override = asyncio.run(
        override_queue_position(
            database, str(second_id), "Urgent sowing window", str(ObjectId())
        )
    )
    queue = asyncio.run(list_queue(database))

    assert override["override_reason"] == "Urgent sowing window"
    assert queue[0]["request"]["id"] == str(second_id)
    assert queue[0]["override_reason"] == "Urgent sowing window"
    saved = database.booking_requests.documents[1]
    assert saved["queue_override_history"][0]["reason"] == "Urgent sowing window"
