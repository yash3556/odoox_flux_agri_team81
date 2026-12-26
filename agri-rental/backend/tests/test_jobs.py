import asyncio
from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace

from bson import ObjectId
from fastapi import UploadFile
from fastapi import HTTPException
import pytest

from app.modules.billing.service import get_bill
from app.modules.jobs.service import (
    complete_job,
    confirm_farmer,
    create_job,
    record_job_readings,
    start_job,
    upload_completion_photo,
)
from app.modules.jobs.schemas import (
    FarmerConfirmationCreate,
    JobCreate,
    JobReadings,
    JobStart,
)
from app.modules.scheduling.reservation_service import create_reservation
from app.modules.scheduling.schemas import ReservationCreate
from scheduling_test_utils import (
    SchedulingDatabase,
    add_booking,
    add_resources,
    reservation_payload,
)


def _create_job(database: SchedulingDatabase) -> tuple[ObjectId, ObjectId]:
    resources = add_resources(database)
    farmer_id = ObjectId()
    database.farmers.documents.append({"_id": farmer_id})
    request_id = add_booking(
        database, datetime.now(timezone.utc), farmer_id=farmer_id
    )
    payload = ReservationCreate(
        **reservation_payload(
            request_id,
            resources,
            "2027-06-10T07:00:00+05:30",
            "2027-06-10T08:00:00+05:30",
        )
    )
    reservation = asyncio.run(create_reservation(database, payload))
    job = asyncio.run(
        create_job(database, JobCreate(reservation_id=reservation["id"]))
    )
    return ObjectId(job["id"]), farmer_id


def test_job_completion_generates_bill(monkeypatch, tmp_path) -> None:
    database = SchedulingDatabase()
    job_id, _ = _create_job(database)
    monkeypatch.setattr(
        "app.modules.jobs.service.get_settings",
        lambda: SimpleNamespace(upload_directory=str(tmp_path)),
    )

    asyncio.run(
        start_job(
            database,
            str(job_id),
            JobStart(start_hour_meter=1200),
        )
    )
    asyncio.run(
        record_job_readings(
            database,
            str(job_id),
            JobReadings(end_hour_meter=1204.5, actual_area_acres=2.5),
        )
    )
    photo = UploadFile(
        filename="field.jpg",
        file=BytesIO(b"\xff\xd8\xff" + b"x" * 32 + b"\xff\xd9"),
    )
    asyncio.run(upload_completion_photo(database, str(job_id), photo))
    asyncio.run(
        confirm_farmer(
            database,
            str(job_id),
            FarmerConfirmationCreate(
                confirmed=True,
                confirmed_by="Farmer One",
            ),
        )
    )

    completed = asyncio.run(complete_job(database, str(job_id)))
    bill = asyncio.run(get_bill(database, completed["bill_id"]))

    assert completed["status"] == "completed"
    assert completed["bill_id"] == bill["id"]
    assert bill["rate_basis"] == "per_acre"
    assert bill["actual_area_acres"] == 2.5
    assert bill["amount_paise"] == 225_000
    assert len(database.bills.documents) == 1


def test_end_hour_meter_cannot_precede_start_meter() -> None:
    database = SchedulingDatabase()
    job_id, _ = _create_job(database)
    asyncio.run(
        start_job(
            database,
            str(job_id),
            JobStart(start_hour_meter=1200),
        )
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            record_job_readings(
                database,
                str(job_id),
                JobReadings(end_hour_meter=1199, actual_area_acres=1),
            )
        )
    assert error.value.detail["code"] == "INVALID_HOUR_METER_RANGE"
