"""Fast, idempotent bulk demo dataset seeder (~150 records per module).

Usage (from backend/):
    python -m scripts.seed_bulk_demo

Uses UpdateOne + $setOnInsert via bulk_write(ordered=False) so it completes in
seconds and NEVER deletes or modifies existing live records.
"""

import asyncio
import random
from datetime import date, datetime, timedelta, timezone

from bson import ObjectId
from bson.decimal128 import Decimal128
from pymongo import AsyncMongoClient, UpdateOne

from app.core.config import get_settings
from app.core.database import create_indexes
from app.modules.settings.service import DEFAULT_RATES, DEFAULT_SETTINGS, SETTINGS_ID

FIRST = ["Ramesh", "Suresh", "Mahesh", "Dinesh", "Rajesh", "Mukesh", "Harish", "Mohan", "Kailash", "Narayan", "Gopal", "Vinod", "Anil", "Kamlesh", "Deepak", "Santosh", "Ashok", "Prakash", "Sita", "Radha", "Geeta", "Kamla", "Sunita", "Anita", "Rekha", "Manoj", "Pankaj", "Rohit", "Amit", "Vikram"]
LAST = ["Patel", "Patidar", "Yadav", "Verma", "Chouhan", "Solanki", "Prajapat", "Rathore", "Malviya", "Joshi", "Thakur", "Sharma", "Tiwari", "Dubey", "Choudhary", "Meena", "Lodhi", "Gurjar", "Parmar", "Jat"]
BASE_VILLAGES = ["Sanwer", "Depalpur", "Mhow", "Hatod", "Betma", "Rau", "Kampel", "Simrol", "Gautampura", "Manglia", "Kshipra", "Chandrawatiganj", "Palakhedi", "Kanadia", "Bicholi Mardana", "Khajrana", "Piplyapala", "Pivday", "Tillore Khurd", "Tillore Buzurg", "Baroli", "Dharampuri", "Ajnod", "Palia", "Buda", "Sagore", "Kishanganj", "Pigdambar", "Manpur", "Kodariya"]
TEHSILS = ["Indore", "Sanwer", "Depalpur", "Mhow", "Hatod"]
CROPS = ["Soybean", "Wheat", "Gram", "Onion", "Potato", "Garlic", "Maize", "Cotton"]
SOILS = ["Black soil", "Clay", "Loam", "Red soil", "Alluvial"]
IRRIGATION = ["Borewell", "Canal", "Drip", "Sprinkler", "Rainfed"]
BRANDS = {"tractor": [("Mahindra", "575 DI"), ("John Deere", "5310"), ("Swaraj", "744 FE"), ("Sonalika", "DI 750")], "seed_drill": [("Shaktiman", "ZT-11"), ("Fieldking", "SD-9")], "combine_harvester": [("Preet", "987"), ("Kartar", "4000")], "straw_reaper": [("Fieldking", "FKSR-24"), ("Vishwakarma", "VK-57")]}
RATES = {"tractor_rotavator": (100_000, "per_hour"), "seed_drill": (90_000, "per_acre"), "combine_harvester": (200_000, "per_acre"), "straw_reaper": (150_000, "per_acre")}
SHIFTS = [{"weekday": d, "starts_at": "06:00", "ends_at": "20:00"} for d in range(7)]


def _oid(tag: str) -> ObjectId:
    return ObjectId(tag.encode("utf-8")[:12].ljust(12, b"\x00"))


def _day(rng: random.Random, idx: int) -> date:
    return date(2026, 7 + (idx % 6), rng.randint(1, 26))


async def _flush(col, ops: list[UpdateOne]) -> None:
    if ops:
        await col.bulk_write(ops, ordered=False)


async def seed_bulk(count: int = 150) -> None:
    rng = random.Random(20261227)
    s = get_settings()
    client = AsyncMongoClient(s.mongodb_uri, tz_aware=True)
    try:
        db = client[s.mongodb_database]
        await create_indexes(db)
        now = datetime.now(timezone.utc)

        await db.app_settings.update_one({"_id": SETTINGS_ID}, {"$setOnInsert": {**DEFAULT_SETTINGS, "updated_at": now}}, upsert=True)
        await _flush(db.service_rates, [UpdateOne({"rental_type": r["rental_type"]}, {"$setOnInsert": {**r, "updated_at": now}}, upsert=True) for r in DEFAULT_RATES])
        await db.district_conversions.update_one({"district_key": "indore"}, {"$setOnInsert": {"district": "Indore", "district_key": "indore", "bigha_acres": Decimal128("0.625"), "source_note": "Standard Indore factor", "updated_at": now}}, upsert=True)

        # 1. Villages
        v_names, v_ops = [], []
        for i in range(1, count + 1):
            base = BASE_VILLAGES[(i - 1) % len(BASE_VILLAGES)]
            name = base if i <= len(BASE_VILLAGES) else f"{base} Sector {(i - 1) // len(BASE_VILLAGES)}"
            key = f"{name.casefold()}::indore"
            v_names.append(name)
            v_ops.append(UpdateOne({"village_key": key}, {"$setOnInsert": {"name": name, "district": "Indore", "tehsil": TEHSILS[i % len(TEHSILS)], "village_key": key, "distance_from_hub_km": float(rng.randint(8, 55)), "sarpanch_name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "sarpanch_phone": f"96000{i:05d}", "is_active": True, "created_at": now, "updated_at": now}}, upsert=True))
        await _flush(db.villages, v_ops)

        # 2. Operators
        op_ops, op_codes = [], []
        for i in range(1, count + 1):
            code = f"DMO-{i:03d}"
            op_codes.append(code)
            wtype = "monthly" if i % 2 == 0 else "daily"
            wrate = rng.randint(15, 24) * 100_000 if wtype == "monthly" else rng.randint(60, 90) * 1_000
            op_ops.append(UpdateOne({"employee_code": code}, {"$setOnInsert": {"_id": _oid(f"op{i:04d}"), "employee_code": code, "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "phone": f"95000{i:05d}", "employment_type": "permanent" if wtype == "monthly" else "seasonal", "wage_type": wtype, "wage_rate_paise": wrate, "shifts": SHIFTS, "is_active": True, "created_at": now, "updated_at": now}}, upsert=True))
        await _flush(db.operators, op_ops)
        op_map = {d["employee_code"]: d for d in await db.operators.find({"employee_code": {"$in": op_codes}}, {"employee_code": 1, "name": 1}).to_list(length=count + 10)}
        op_ids = [op_map[c]["_id"] for c in op_codes]
        op_names = [op_map[c]["name"] for c in op_codes]

        # 3. Machines
        pool = ["tractor"] * 7 + ["seed_drill"] * 4 + ["combine_harvester"] * 2 + ["straw_reaper"] * 2
        m_ops, m_codes = [], []
        for i in range(1, count + 1):
            code = f"DMM-{i:03d}"
            m_codes.append(code)
            mtype = pool[(i - 1) % len(pool)]
            mfr, mdl = rng.choice(BRANDS[mtype])
            hrs = float(rng.randint(50, 1200))
            st = rng.choice(["available", "available", "available", "available", "booked", "working", "maintenance", "breakdown"])
            m_ops.append(UpdateOne({"code": code}, {"$setOnInsert": {"_id": _oid(f"mc{i:04d}"), "code": code, "name": f"{mfr} {mdl} #{i}", "machine_type": mtype, "manufacturer": mfr, "model": mdl, "registration_number": f"MP09DM{1000 + i}", "purchase_date": f"202{rng.randint(1,5)}-{rng.randint(1,12):02d}-15", "purchase_cost_paise": rng.randint(120, 2800) * 100_000, "current_meter_hours": hrs, "condition": "good", "availability_status": st, "assigned_operator_id": op_ids[i % count], "service_interval_hours": 250.0, "last_service_hours": max(0.0, hrs - 120), "next_service_due_hours": hrs + rng.randint(-20, 180), "total_maintenance_cost_paise": rng.randint(5, 40) * 10_000, "is_active": True, "created_at": now, "updated_at": now}}, upsert=True))
        await _flush(db.machines, m_ops)
        m_map = {d["code"]: d for d in await db.machines.find({"code": {"$in": m_codes}}, {"code": 1}).to_list(length=count + 10)}
        m_ids = [m_map[c]["_id"] for c in m_codes]

        # 4. Farmers & Fields
        fm_ops, fm_mobiles = [], []
        for i in range(1, count + 1):
            mob = f"97000{i:05d}"
            fm_mobiles.append(mob)
            fm_ops.append(UpdateOne({"mobile": mob}, {"$setOnInsert": {"_id": _oid(f"fm{i:04d}"), "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "mobile": mob, "village": v_names[(i - 1) % len(v_names)], "district": "Indore", "state": "Madhya Pradesh", "preferred_language": "hindi" if i % 2 == 0 else "english", "mobile_verified_at": now if i % 3 == 0 else None, "created_at": now, "updated_at": now}}, upsert=True))
        await _flush(db.farmers, fm_ops)
        fm_map = {d["mobile"]: d for d in await db.farmers.find({"mobile": {"$in": fm_mobiles}}, {"mobile": 1, "name": 1, "village": 1}).to_list(length=count + 10)}
        f_ids = [fm_map[m]["_id"] for m in fm_mobiles]
        f_names = [fm_map[m]["name"] for m in fm_mobiles]
        f_villages = [fm_map[m]["village"] for m in fm_mobiles]

        fl_ops, fl_ids = [], []
        for i in range(1, count + 1):
            fid = _oid(f"fl{i:04d}")
            fl_ids.append(fid)
            area = str(round(rng.uniform(1.5, 9.5), 1))
            fl_ops.append(UpdateOne({"_id": fid}, {"$setOnInsert": {"farmer_id": f_ids[i - 1], "name": f"{f_villages[i - 1]} Plot #{i}", "village": f_villages[i - 1], "district": "Indore", "state": "Madhya Pradesh", "area_value": Decimal128(area), "area_unit": "acre", "conversion_acres_per_unit": Decimal128("1"), "area_acres": Decimal128(area), "crop": rng.choice(CROPS), "soil_type": rng.choice(SOILS), "irrigation_type": rng.choice(IRRIGATION), "created_at": now, "updated_at": now}}, upsert=True))
        await _flush(db.fields, fl_ops)

        # 5. Tools & Checkouts
        tl_ops, tc_ops, tl_codes = [], [], []
        for i in range(1, count + 1):
            code = f"DMT-{i:03d}"
            tl_codes.append(code)
            cat = rng.choice(["sprayer", "water_pump", "cutter", "general"])
            qty = rng.randint(4, 15)
            out_q = 1 if i % 3 == 0 else 0
            tl_ops.append(UpdateOne({"code": code}, {"$setOnInsert": {"_id": _oid(f"tl{i:04d}"), "code": code, "name": f"{cat.replace('_',' ').title()} Unit #{i}", "category": cat, "total_quantity": qty, "available_quantity": qty - out_q, "rented_quantity": out_q, "daily_rate_paise": rng.choice([25_000, 30_000, 35_000]), "deposit_paise": rng.choice([50_000, 75_000, 100_000]), "overdue_fee_per_day_paise": 30_000, "condition": "good", "is_active": True, "created_at": now, "updated_at": now}}, upsert=True))
        await _flush(db.tools, tl_ops)
        tl_map = {d["code"]: d for d in await db.tools.find({"code": {"$in": tl_codes}}, {"code": 1, "name": 1}).to_list(length=count + 10)}
        for i in range(1, count + 1):
            d = _day(rng, i)
            ret = i % 3 != 0
            tdoc = tl_map[tl_codes[i - 1]]
            tc_ops.append(UpdateOne({"_id": _oid(f"tc{i:04d}")}, {"$setOnInsert": {"tool_id": tdoc["_id"], "tool_name": tdoc["name"], "farmer_id": f_ids[i - 1], "farmer_name": f_names[i - 1], "quantity": 1, "checkout_date": d.isoformat(), "expected_return_date": (d + timedelta(days=2)).isoformat(), "actual_return_date": (d + timedelta(days=2)).isoformat() if ret else None, "deposit_collected_paise": 50_000, "rental_charge_paise": 60_000 if ret else 0, "overdue_charge_paise": 0, "damage_deduction_paise": 0, "deposit_refund_paise": 50_000 if ret else None, "status": "returned" if ret else "out", "created_at": datetime(d.year, d.month, d.day, tzinfo=timezone.utc)}}, upsert=True))
        await _flush(db.tool_checkouts, tc_ops)

        # 6. Travel times & rainfall
        tr_ops, rn_ops = [], []
        for i in range(1, count + 1):
            v1, v2 = v_names[(i - 1) % len(v_names)], v_names[i % len(v_names)]
            if v1 != v2:
                tr_ops.append(UpdateOne({"from_key": v1.casefold(), "to_key": v2.casefold()}, {"$setOnInsert": {"from_village": v1, "from_key": v1.casefold(), "to_village": v2, "to_key": v2.casefold(), "travel_minutes": rng.randint(15, 65), "updated_at": now}}, upsert=True))
            rd = _day(rng, i)
            rv = v_names[(i - 1) % 30]
            mm = round(rng.uniform(0, 125) if i % 10 == 0 else rng.uniform(0, 45), 1)
            rn_ops.append(UpdateOne({"village_key": rv.casefold(), "day": rd.isoformat()}, {"$setOnInsert": {"village": rv, "village_key": rv.casefold(), "day": rd.isoformat(), "rainfall_mm": mm, "source_note": "Demo gauge entry", "recorded_at": now}}, upsert=True))
        await _flush(db.village_travel_times, tr_ops)
        await _flush(db.rainfall_records, rn_ops)

        # 7. Bookings, Jobs, Bills, Payments
        bk_ops, jb_ops, bl_ops, py_ops = [], [], [], []
        for i in range(1, count + 1):
            idx = i - 1
            d = _day(rng, idx)
            dt = datetime(d.year, d.month, d.day, rng.randint(6, 14), 0, tzinfo=timezone.utc)
            rtype = rng.choice(list(RATES.keys()))
            rate_paise, basis = RATES[rtype]
            bk_id, res_id, job_id, bill_id, pay_id = _oid(f"bk{i:04d}"), _oid(f"rs{i:04d}"), _oid(f"jb{i:04d}"), _oid(f"bl{i:04d}"), _oid(f"py{i:04d}")
            bk_ops.append(UpdateOne({"_id": bk_id}, {"$setOnInsert": {"source": rng.choice(["call", "farmer_portal", "walk_in", "whatsapp_voice_note", "sarpanch_group"]), "farmer_id": f_ids[idx], "field_id": fl_ids[idx], "group_booking_id": None, "contact_name": f_names[idx], "contact_mobile": fm_mobiles[idx], "village": f_villages[idx], "district": "Indore", "rental_type": rtype, "requested_date": d.isoformat(), "reported_area_value": round(rng.uniform(1.5, 6.0), 1), "reported_area_unit": "acre", "crop": rng.choice(CROPS), "group_name": None, "group_size": None, "agreed_rate_paise": None, "agreed_rate_basis": None, "notes": None, "missing_information": [], "status": rng.choice(["received", "reviewed", "needs_information"]) if i > 130 else "received", "created_at": dt, "updated_at": dt}}, upsert=True))
            qty = round(rng.uniform(1.5, 6.0), 1)
            sub = int(qty * rate_paise)
            jst = rng.choice(["completed", "completed", "completed", "completed", "in_progress", "scheduled", "awaiting_confirmation"])
            jb_ops.append(UpdateOne({"_id": job_id}, {"$setOnInsert": {"reservation_id": res_id, "booking_request_id": bk_id, "farmer_id": f_ids[idx], "field_id": fl_ids[idx], "village": f_villages[idx], "rental_type": rtype, "machine_ids": [m_ids[idx]], "operator_id": op_ids[idx], "scheduled_starts_at": dt, "scheduled_ends_at": dt + timedelta(hours=2), "agreed_rate_paise": rate_paise, "agreed_rate_basis": basis, "status": jst, "start_hour_meter": 100.0, "end_hour_meter": round(100.0 + qty, 1), "actual_area_acres": qty, "completion_photo": None, "farmer_confirmation": None, "delay_reports": [], "bill_id": bill_id, "started_at": dt, "completed_at": dt + timedelta(hours=2) if jst == "completed" else None, "created_at": dt, "updated_at": dt}}, upsert=True))
            bst, paid = ("partially_paid", sub // 2) if i % 5 == 0 else (("due", 0) if i % 7 == 0 else (("draft", 0) if i % 13 == 0 else ("paid", sub)))
            bl_ops.append(UpdateOne({"_id": bill_id}, {"$setOnInsert": {"invoice_number": f"DEMO-{d.year}-{i:04d}", "job_id": job_id, "farmer_id": f_ids[idx], "rental_type": rtype, "rate_paise": rate_paise, "rate_basis": basis, "meter_hours": qty if basis == "per_hour" else None, "actual_area_acres": qty if basis == "per_acre" else None, "subtotal_paise": sub, "extra_charges_paise": 0, "discount_paise": 0, "tax_paise": 0, "amount_paise": sub, "paid_paise": paid, "balance_paise": sub - paid, "status": bst, "issued_at": None if bst == "draft" else dt, "created_at": dt, "updated_at": dt}}, upsert=True))
            py_ops.append(UpdateOne({"_id": pay_id}, {"$setOnInsert": {"receipt_number": f"DRCP-{d.year}-{i:05d}", "bill_id": bill_id, "farmer_id": f_ids[idx], "amount_paise": paid if paid > 0 else sub, "method": rng.choice(["cash", "upi", "bank_transfer", "online"]), "reference_number": f"UTRDM{i:07d}", "idempotency_key": f"demo-pay-{i}", "payment_date": d.isoformat(), "status": "completed" if paid > 0 else "pending", "recorded_by": "000000000000000000000001", "recorded_by_name": "Dharti Admin", "paid_at": dt}}, upsert=True))
        await _flush(db.booking_requests, bk_ops)
        await _flush(db.jobs, jb_ops)
        await _flush(db.bills, bl_ops)
        await _flush(db.payments, py_ops)

        # 8. Fuel, Maintenance, Incidents, Expenses, Attendance, Wages, Loans, Subsidies, Notifications
        await db.subsidy_schemes.update_one({"code": "SMAM-2025"}, {"$setOnInsert": {"_id": _oid("smam2025"), "code": "SMAM-2025", "name": "Sub-Mission on Agricultural Mechanization", "category": "Machinery", "department": "Dept. of Agriculture", "subsidy_type": "percentage", "subsidy_percent": 40.0, "max_amount_paise": 100_000_00, "is_active": True, "created_at": now, "updated_at": now}}, upsert=True)
        sc = await db.subsidy_schemes.find_one({"code": "SMAM-2025"}, {"_id": 1, "name": 1})

        fu_ops, mt_ops, in_ops, ex_ops, at_ops, wg_ops, ln_ops, sb_ops, nt_ops = [], [], [], [], [], [], [], [], []
        for i in range(1, count + 1):
            idx = i - 1
            d = _day(rng, idx)
            dt = datetime(d.year, d.month, d.day, 10, 0, tzinfo=timezone.utc)
            ltr = round(rng.uniform(8, 35), 1)
            fu_ops.append(UpdateOne({"_id": _oid(f"fu{i:04d}")}, {"$setOnInsert": {"machine_id": m_ids[idx], "job_id": _oid(f"jb{i:04d}"), "liters": ltr, "cost_paise": int(ltr * 9500), "hour_meter": float(100 + i), "source_note": f"Pump {f_villages[idx]}", "refilled_at": dt, "recorded_by": ObjectId("000000000000000000000001"), "created_at": dt}}, upsert=True))
            mt_ops.append(UpdateOne({"_id": _oid(f"mt{i:04d}")}, {"$setOnInsert": {"machine_id": m_ids[idx], "machine_code": m_codes[idx], "work_type": rng.choice(["scheduled_service", "repair", "inspection", "parts_replacement"]), "description": f"Service check #{i}", "mechanic_name": "Shyam Mistri", "spare_parts": "Filter & oil", "cost_paise": rng.randint(5, 45) * 10_000, "service_date": d.isoformat(), "status": rng.choice(["completed", "completed", "in_progress", "scheduled"]), "created_at": dt}}, upsert=True))
            in_ops.append(UpdateOne({"_id": _oid(f"in{i:04d}")}, {"$setOnInsert": {"machine_id": m_ids[idx], "machine_code": m_codes[idx], "incident_type": rng.choice(["breakdown", "stuck_in_field", "hydraulic_leak", "electrical"]), "severity": rng.choice(["low", "medium", "high", "critical"]), "location": f_villages[idx], "description": f"Field issue report #{i}", "affected_reservation_ids": [], "status": rng.choice(["closed", "closed", "resolved", "open"]), "created_at": dt}}, upsert=True))
            ex_ops.append(UpdateOne({"_id": _oid(f"ex{i:04d}")}, {"$setOnInsert": {"category": rng.choice(["fuel", "maintenance", "spare_parts", "salary", "loan_emi", "insurance", "office", "other"]), "description": f"Operating expense #{i}", "amount_paise": rng.randint(5, 80) * 10_000, "expense_date": d.isoformat(), "machine_id": m_ids[idx] if i % 2 == 0 else None, "vendor": f"Vendor {f_villages[idx]}", "payment_method": rng.choice(["cash", "upi", "bank_transfer"]), "created_at": dt}}, upsert=True))
            at_ops.append(UpdateOne({"operator_id": op_ids[idx], "day": d.isoformat()}, {"$setOnInsert": {"operator_id": op_ids[idx], "day": d.isoformat(), "status": rng.choice(["present", "present", "present", "half_day", "leave"]), "hours_worked": 8.0, "updated_at": dt}}, upsert=True))
            earned = rng.randint(14, 22) * 100_000
            adv = rng.choice([0, 100_000, 200_000])
            paid_w = earned - adv if i % 3 != 0 else (earned - adv) // 2
            wg_ops.append(UpdateOne({"_id": _oid(f"wg{i:04d}")}, {"$setOnInsert": {"operator_id": op_ids[idx], "operator_name": op_names[idx], "period": d.strftime("%Y-%m"), "days_worked": rng.randint(20, 28), "earned_paise": earned, "advance_paise": adv, "paid_paise": paid_w, "outstanding_paise": earned - adv - paid_w, "status": "paid" if paid_w == earned - adv else "partially_paid", "created_at": dt}}, upsert=True))
            prin = rng.randint(2, 12) * 10_000_000
            paid_emis = rng.randint(1, 24)
            ln_ops.append(UpdateOne({"_id": _oid(f"ln{i:04d}")}, {"$setOnInsert": {"lender_name": rng.choice(["SBI Agri Branch", "HDFC Tractor Finance", "Bank of Baroda", "ICICI Rural"]), "machine_id": m_ids[idx], "principal_paise": prin, "annual_interest_rate": 9.5, "tenure_months": 36, "emi_amount_paise": prin // 30, "paid_emis": paid_emis, "remaining_balance_paise": max(0, prin - paid_emis * (prin // 36)), "start_date": "2025-06-01", "status": "closed" if paid_emis >= 36 else "active", "created_at": dt}}, upsert=True))
            sst = rng.choice(["draft", "submitted", "approved", "amount_received"])
            clm = rng.randint(2, 10) * 1_000_000
            apr = clm if sst in {"approved", "amount_received"} else 0
            rec = clm if sst == "amount_received" else 0
            sb_ops.append(UpdateOne({"_id": _oid(f"sb{i:04d}")}, {"$setOnInsert": {"scheme_id": sc["_id"], "scheme_name": sc["name"], "reference_number": f"MP-SUB-2026-{i:04d}", "beneficiary_type": "business" if i % 2 == 0 else "farmer", "beneficiary_name": "Dharti Agri Rentals" if i % 2 == 0 else f_names[idx], "farmer_id": None if i % 2 == 0 else f_ids[idx], "machine_id": m_ids[idx], "purchase_cost_paise": clm * 2, "claimed_amount_paise": clm, "approved_amount_paise": apr, "received_amount_paise": rec, "pending_amount_paise": max(0, apr - rec), "status": sst, "application_date": d.isoformat(), "created_at": dt}}, upsert=True))
            nt_ops.append(UpdateOne({"_id": _oid(f"nt{i:04d}")}, {"$setOnInsert": {"event_type": rng.choice(["registration", "request_received", "booking_rescheduled"]), "recipient_mobile": fm_mobiles[idx], "language": "hi", "channel": "whatsapp_click_to_chat", "message": f"नमस्ते {f_names[idx]} जी, आपकी बुकिंग का अपडेट उपलब्ध है।", "whatsapp_url": f"https://wa.me/91{fm_mobiles[idx]}", "delivery_status": "ready_for_preview", "related_entity_type": "booking_request", "related_entity_id": str(_oid(f"bk{i:04d}")), "created_at": dt}}, upsert=True))

        for name, ops in [("fuel_refills", fu_ops), ("maintenance_records", mt_ops), ("incidents", in_ops), ("expenses", ex_ops), ("operator_attendance", at_ops), ("operator_wages", wg_ops), ("loans", ln_ops), ("subsidy_applications", sb_ops), ("notification_outbox", nt_ops)]:
            await _flush(db[name], ops)

        print("Bulk demo seed complete! Final collection counts:")
        for c in ["villages", "farmers", "fields", "operators", "machines", "tools", "tool_checkouts", "village_travel_times", "rainfall_records", "booking_requests", "jobs", "bills", "payments", "fuel_refills", "maintenance_records", "incidents", "expenses", "operator_attendance", "operator_wages", "loans", "subsidy_applications", "notification_outbox"]:
            print(f"  {c}: {await db[c].count_documents({})}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(seed_bulk(150))
