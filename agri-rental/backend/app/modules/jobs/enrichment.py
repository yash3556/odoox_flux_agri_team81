from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from bson import ObjectId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

LOCAL_ZONE = ZoneInfo("Asia/Kolkata")


async def enrich_jobs(database: AsyncDatabase, jobs: list[dict]) -> list[dict]:
    if not jobs:
        return []
    farmer_ids = {ObjectId(j["farmer_id"]) for j in jobs if j.get("farmer_id")}
    field_ids = {ObjectId(j["field_id"]) for j in jobs if j.get("field_id")}
    op_ids = {ObjectId(j["operator_id"]) for j in jobs if j.get("operator_id")}
    machine_ids = {ObjectId(mid) for j in jobs for mid in j.get("machine_ids", [])}
    bill_ids = {ObjectId(j["bill_id"]) for j in jobs if j.get("bill_id")}

    farmers = {}
    if farmer_ids and hasattr(database, "farmers"):
        for f in await database.farmers.find({"_id": {"$in": list(farmer_ids)}}).to_list(length=500):
            farmers[str(f["_id"])] = f
    fields = {}
    if field_ids and hasattr(database, "fields"):
        for fl in await database.fields.find({"_id": {"$in": list(field_ids)}}).to_list(length=500):
            fields[str(fl["_id"])] = fl
    ops = {}
    if op_ids and hasattr(database, "operators"):
        for o in await database.operators.find({"_id": {"$in": list(op_ids)}}).to_list(length=500):
            ops[str(o["_id"])] = o
    machines = {}
    if machine_ids and hasattr(database, "machines"):
        for m in await database.machines.find({"_id": {"$in": list(machine_ids)}}).to_list(length=500):
            machines[str(m["_id"])] = f"{m.get('code', '')} · {m.get('name', '')}".strip(" ·")
    bills = {}
    if bill_ids and hasattr(database, "bills"):
        for b in await database.bills.find({"_id": {"$in": list(bill_ids)}}).to_list(length=500):
            bills[str(b["_id"])] = b.get("status")

    enriched = []
    for job in jobs:
        row = dict(job)
        farmer = farmers.get(str(row.get("farmer_id", "")))
        field = fields.get(str(row.get("field_id", "")))
        op = ops.get(str(row.get("operator_id", "")))
        row["farmer_name"] = farmer.get("name") if farmer else None
        row["farmer_mobile"] = farmer.get("mobile") if farmer else None
        row["field_name"] = field.get("name") if field else None
        row["operator_name"] = f"{op.get('employee_code', '')} · {op.get('name', '')}".strip(" ·") if op else None
        row["machine_labels"] = [machines.get(str(mid), str(mid)[:8]) for mid in row.get("machine_ids", [])]
        row["bill_status"] = bills.get(str(row.get("bill_id", "")))
        row["delay_reports"] = [
            {**d, "reported_at": d["reported_at"].isoformat() if isinstance(d.get("reported_at"), datetime) else d.get("reported_at")}
            for d in (row.get("delay_reports") or [])
        ]
        enriched.append(row)
    return enriched


def filter_jobs_by_day(jobs: list[dict], day: date | None) -> list[dict]:
    if day is None:
        return jobs
    return [
        j for j in jobs
        if isinstance(j.get("scheduled_starts_at"), datetime)
        and j["scheduled_starts_at"].astimezone(LOCAL_ZONE).date() == day
    ]


async def accept_assigned_job(database: AsyncDatabase, job: dict) -> dict:
    if job["status"] not in {"scheduled", "assigned"}:
        raise HTTPException(
            status_code=409,
            detail={"code": "JOB_NOT_ACCEPTABLE", "message": "Only scheduled or assigned jobs can be accepted."},
        )
    now = datetime.now(timezone.utc)
    await database.jobs.update_one(
        {"_id": job["_id"], "status": job["status"]},
        {"$set": {"status": "accepted", "accepted_at": now, "updated_at": now}},
    )
    updated = await database.jobs.find_one({"_id": job["_id"]})
    return updated
