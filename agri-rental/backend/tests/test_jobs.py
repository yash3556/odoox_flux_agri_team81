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
    assert bill["status"] == "draft"
    assert bill["rate_basis"] == "per_acre"
    assert bill["actual_area_acres"] == 2.5
    assert bill["amount_paise"] == 225_000
    assert len(database.bills.documents) == 1


def test_duplicate_job_rejected_and_accept_flow() -> None:
    from app.modules.jobs.enrichment import accept_assigned_job
    from app.modules.jobs.service import _require_job, list_jobs
    from datetime import date

    database = SchedulingDatabase()
    job_id, _ = _create_job(database)
    existing_job = asyncio.run(_require_job(database, str(job_id)))

    # Duplicate job for same reservation must raise 409
    with pytest.raises(HTTPException) as err:
        asyncio.run(create_job(database, JobCreate(reservation_id=str(existing_job["reservation_id"]))))
    assert err.value.status_code == 409
    assert err.value.detail["code"] == "JOB_ALREADY_EXISTS"

    # Accept then start
    accepted = asyncio.run(accept_assigned_job(database, existing_job))
    assert accepted["status"] == "accepted"
    started = asyncio.run(start_job(database, str(job_id), JobStart(start_hour_meter=100)))
    assert started["status"] == "in_progress"

    # Date filter works on list_jobs
    assert len(asyncio.run(list_jobs(database, day=date(2027, 6, 10)))) == 1
    assert len(asyncio.run(list_jobs(database, day=date(2027, 6, 11)))) == 0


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
