import asyncio
from datetime import datetime, timezone

from bson import ObjectId

from app.modules.fuel.schemas import FuelRefillCreate
from app.modules.fuel.service import create_fuel_refill, list_fuel_refills
from scheduling_test_utils import SchedulingDatabase


def test_fuel_refill_is_linked_to_machine_and_job() -> None:
    database = SchedulingDatabase()
    machine_id = ObjectId()
    job_id = ObjectId()
    actor_id = ObjectId()
    database.machines.documents.append({"_id": machine_id})
    database.jobs.documents.append(
        {"_id": job_id, "machine_ids": [machine_id]}
    )

    refill = asyncio.run(
        create_fuel_refill(
            database,
            FuelRefillCreate(
                machine_id=str(machine_id),
                job_id=str(job_id),
                liters=40,
                cost_paise=4_000_00,
                hour_meter=1200,
                refilled_at=datetime(2027, 6, 10, 9, tzinfo=timezone.utc),
            ),
            str(actor_id),
        )
    )
    listed = asyncio.run(
        list_fuel_refills(database, machine_id=str(machine_id), job_id=str(job_id))
    )

    assert refill["machine_id"] == str(machine_id)
    assert refill["job_id"] == str(job_id)
    assert listed[0]["liters"] == 40
