from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.audit import log_audit
from app.core.database import serialize_document
from app.core.permissions import CurrentUser
from app.modules.billing.schemas import BillAdjustment


def _oid(value: str, code: str, message: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail={"code": code, "message": message}) from None


def _bill_view(document: dict) -> dict:
    result = serialize_document(document)
    for key in ("job_id", "reservation_id", "booking_request_id", "farmer_id", "operator_id"):
        if result.get(key) is not None:
            result[key] = str(result[key])
    result["machine_ids"] = [str(value) for value in result.get("machine_ids", [])]
    amount = int(result.get("amount_paise", 0))
    paid = int(result.get("paid_paise", 0))
    result.setdefault("subtotal_paise", amount)
    result.setdefault("extra_charges_paise", 0)
    result.setdefault("discount_paise", 0)
    result.setdefault("tax_paise", 0)
    result.setdefault("deposit_paise", 0)
    result["paid_paise"] = paid
    result["balance_paise"] = max(0, amount - paid) if result.get("status") != "cancelled" else 0
    if result.get("status") == "cancelled":
        result["payment_status"] = "unpaid"
    elif result["balance_paise"] == 0 and amount > 0:
        result["payment_status"] = "paid"
    elif paid > 0:
        result["payment_status"] = "partially_paid"
    else:
        result["payment_status"] = "unpaid"
    return result


def _bill_amount(job: dict) -> tuple[int, float | None, float | None]:
    rate = job.get("agreed_rate_paise")
    basis = job.get("agreed_rate_basis")
    if rate is None or basis is None:
        raise HTTPException(status_code=409, detail={"code": "JOB_RATE_NOT_CONFIGURED", "message": "The job does not have a configured billing rate."})
    meter_hours = None
    area_acres = None
    if basis == "per_hour":
        start_meter = job.get("start_hour_meter")
        end_meter = job.get("end_hour_meter")
        if start_meter is None or end_meter is None:
            raise HTTPException(status_code=409, detail={"code": "JOB_HOUR_METERS_MISSING", "message": "Hour meter readings are required."})
        meter_hours = round(float(end_meter) - float(start_meter), 2)
        amount = round(rate * meter_hours)
    elif basis == "per_acre":
        area_acres = job.get("actual_area_acres")
        if area_acres is None:
            raise HTTPException(status_code=409, detail={"code": "JOB_AREA_MISSING", "message": "Actual area is required."})
        amount = round(rate * float(area_acres))
    elif basis in {"per_day", "per_job"}:
        amount = int(rate)
    else:
        raise HTTPException(status_code=409, detail={"code": "JOB_RATE_BASIS_INVALID", "message": "The billing basis is not supported."})
    return amount, meter_hours, area_acres


async def _next_invoice_number(database: AsyncDatabase) -> str:
    year = datetime.now(timezone.utc).year
    prefix = "DAR"
    try:
        settings_doc = await database.app_settings.find_one({"_id": "dharti-business-settings"})
        if settings_doc and settings_doc.get("invoice_prefix"):
            prefix = str(settings_doc["invoice_prefix"]).upper()
        counter = await database.counters.find_one_and_update(
            {"_id": f"invoice-{year}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=True
        )
        seq = int(counter["seq"]) if counter else 1
    except Exception:
        seq = int(datetime.now(timezone.utc).timestamp()) % 100000
    return f"{prefix}-{year}-{seq:04d}"


async def generate_bill(database: AsyncDatabase, job: dict) -> dict:
    existing = await database.bills.find_one({"job_id": job["_id"]})
    if existing is not None:
        return existing
    subtotal, meter_hours, area_acres = _bill_amount(job)
    inv_no = await _next_invoice_number(database)
    now = datetime.now(timezone.utc)
    document = {
        "invoice_number": inv_no,
        "job_id": job["_id"],
        "reservation_id": job["reservation_id"],
        "booking_request_id": job["booking_request_id"],
        "farmer_id": job["farmer_id"],
        "rental_type": job["rental_type"],
        "machine_ids": job["machine_ids"],
        "operator_id": job["operator_id"],
        "rate_paise": job["agreed_rate_paise"],
        "rate_basis": job["agreed_rate_basis"],
        "meter_hours": meter_hours,
        "actual_area_acres": area_acres,
        "subtotal_paise": subtotal,
        "extra_charges_paise": 0,
        "discount_paise": 0,
        "tax_paise": 0,
        "deposit_paise": 0,
        "amount_paise": subtotal,
        "paid_paise": 0,
        "balance_paise": subtotal,
        "status": "draft",
        "issued_at": None,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await database.bills.insert_one(document)
    except DuplicateKeyError:
        existing = await database.bills.find_one({"job_id": job["_id"]})
        if existing is None:
            raise
        return existing
    document["_id"] = result.inserted_id
    return document


async def list_bills(
    database: AsyncDatabase, farmer_id: str | None = None, status: str | None = None
) -> list[dict]:
    query: dict = {}
    if farmer_id is not None:
        query["farmer_id"] = _oid(farmer_id, "INVALID_FARMER_ID", "Farmer ID is invalid.")
    if status is not None:
        query["status"] = status
    documents = await database.bills.find(query).sort("created_at", -1).to_list(length=500)
    return [_bill_view(document) for document in documents]


async def get_bill(database: AsyncDatabase, bill_id: str) -> dict:
    identifier = _oid(bill_id, "INVALID_BILL_ID", "Bill ID is invalid.")
    document = await database.bills.find_one({"_id": identifier})
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Bill was not found."})
    return _bill_view(document)


async def adjust_bill(database: AsyncDatabase, bill_id: str, payload: BillAdjustment, actor: CurrentUser) -> dict:
    identifier = _oid(bill_id, "INVALID_BILL_ID", "Bill ID is invalid.")
    doc = await database.bills.find_one({"_id": identifier})
    if doc is None:
        raise HTTPException(status_code=404, detail={"code": "BILL_NOT_FOUND", "message": "Bill was not found."})
    if doc.get("status") == "cancelled":
        raise HTTPException(status_code=409, detail={"code": "BILL_CANCELLED", "message": "Cancelled bills cannot be adjusted."})
    subtotal = int(doc.get("subtotal_paise", doc["amount_paise"]))
    extra = payload.extra_charges_paise if payload.extra_charges_paise is not None else int(doc.get("extra_charges_paise", 0))
    discount = payload.discount_paise if payload.discount_paise is not None else int(doc.get("discount_paise", 0))
    tax = payload.tax_paise if payload.tax_paise is not None else int(doc.get("tax_paise", 0))
    deposit = payload.deposit_paise if payload.deposit_paise is not None else int(doc.get("deposit_paise", 0))
    new_total = max(0, subtotal + extra - discount + tax)
    paid = int(doc.get("paid_paise", 0))
    if new_total < paid:
        raise HTTPException(status_code=422, detail={"code": "TOTAL_BELOW_PAID", "message": "Adjusted invoice total cannot be less than already paid amount."})
    new_balance = new_total - paid
    new_status = "paid" if new_balance == 0 and new_total > 0 else ("partially_paid" if paid > 0 else doc.get("status", "due"))
    now = datetime.now(timezone.utc)
    changes = {
        "subtotal_paise": subtotal,
        "extra_charges_paise": extra,
        "discount_paise": discount,
        "tax_paise": tax,
        "deposit_paise": deposit,
        "amount_paise": new_total,
        "balance_paise": new_balance,
        "status": new_status,
        "notes": payload.notes if payload.notes is not None else doc.get("notes"),
        "updated_at": now,
    }
    await database.bills.update_one({"_id": identifier}, {"$set": changes})
    await log_audit(database, "bill.adjusted", "bill", f"Adjusted invoice {doc.get('invoice_number', bill_id)} to ₹{new_total / 100:.2f}", bill_id, actor, changes)
    return _bill_view(await database.bills.find_one({"_id": identifier}))
