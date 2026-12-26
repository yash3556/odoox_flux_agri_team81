"""Repeatable, idempotent seed script for Dharti Agri Rentals.

Usage (from backend/):
    python -m scripts.seed
"""

import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal

from bson.decimal128 import Decimal128
from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.core.database import create_indexes
from app.core.security import hash_password
from app.modules.settings.service import DEFAULT_RATES, DEFAULT_SETTINGS, SETTINGS_ID

INDORE_VILLAGES = [
    ("Sanwer", "Sanwer", 28), ("Depalpur", "Depalpur", 42), ("Mhow", "Mhow", 23),
    ("Hatod", "Hatod", 18), ("Betma", "Depalpur", 30), ("Rau", "Indore", 12),
    ("Kampel", "Indore", 22), ("Simrol", "Mhow", 26), ("Gautampura", "Depalpur", 52),
    ("Manglia", "Indore", 15), ("Kshipra", "Sanwer", 31), ("Chandrawatiganj", "Sanwer", 36),
    ("Palakhedi", "Indore", 14), ("Kanadia", "Indore", 10), ("Bicholi Mardana", "Indore", 9),
    ("Khajrana", "Indore", 8), ("Piplyapala", "Indore", 11), ("Pivday", "Indore", 17),
    ("Tillore Khurd", "Indore", 20), ("Tillore Buzurg", "Indore", 21),
    ("Baroli", "Sanwer", 33), ("Dharampuri", "Sanwer", 29), ("Ajnod", "Sanwer", 35),
    ("Palia", "Sanwer", 24), ("Buda", "Depalpur", 38), ("Sagore", "Depalpur", 34),
    ("Kishanganj", "Mhow", 25), ("Pigdambar", "Mhow", 16), ("Manpur", "Mhow", 44),
    ("Kodariya", "Mhow", 24), ("Choral", "Mhow", 39), ("Gawli Palasia", "Mhow", 27),
    ("Rangwasa", "Indore", 13), ("Sinhasa", "Indore", 11), ("Lasudia Mori", "Indore", 12),
    ("Kajlana", "Sanwer", 34), ("Bhaslai", "Sanwer", 26), ("Pithampur Kalan", "Depalpur", 32),
    ("Gokulpur", "Hatod", 21), ("Nainod", "Hatod", 19),
]

MACHINES = [
    *[("TR-0" + str(i), f"Mahindra 575 DI Tractor #{i}", "tractor", "575 DI XP Plus", "Mahindra", f"MP09AB10{10+i}", 850_000_00, 120 + i * 35) for i in range(1, 5)],
    *[("TR-0" + str(i), f"John Deere 5310 Tractor #{i}", "tractor", "5310 GearPro", "John Deere", f"MP09AB10{10+i}", 980_000_00, 90 + i * 28) for i in range(5, 9)],
    *[("SD-0" + str(i), f"Zero-Till Seed Drill #{i}", "seed_drill", "ZT-11 Tyne", "Shaktiman", f"MP09SD20{10+i}", 115_000_00, 40 + i * 12) for i in range(1, 6)],
    ("CH-01", "Preet 987 Combine Harvester #1", "combine_harvester", "987 Self-Propelled", "Preet", "MP09CH3001", 2_600_000_00, 310),
    ("CH-02", "Kartar 4000 Combine Harvester #2", "combine_harvester", "4000 Harvester", "Kartar", "MP09CH3002", 2_800_000_00, 275),
    ("SR-01", "Fieldking Straw Reaper #1", "straw_reaper", "FKSR-2024", "Fieldking", "MP09SR4001", 340_000_00, 145),
    ("SR-02", "Vishwakarma Straw Reaper #2", "straw_reaper", "VK-57", "Vishwakarma", "MP09SR4002", 320_000_00, 130),
]

OPERATORS = [
    ("OP-01", "Ramesh Patidar", "9826010001", "monthly", 1_800_000),
    ("OP-02", "Suresh Verma", "9826010002", "monthly", 1_800_000),
    ("OP-03", "Dinesh Chouhan", "9826010003", "monthly", 1_700_000),
    ("OP-04", "Mahesh Solanki", "9826010004", "monthly", 1_700_000),
    ("OP-05", "Rajesh Yadav", "9826010005", "daily", 75_000),
    ("OP-06", "Mukesh Prajapat", "9826010006", "daily", 75_000),
    ("OP-07", "Kamlesh Rathore", "9826010007", "monthly", 2_200_000),
    ("OP-08", "Gopal Malviya", "9826010008", "monthly", 2_200_000),
    ("OP-09", "Vinod Joshi", "9826010009", "daily", 70_000),
    ("OP-10", "Anil Thakur", "9826010010", "daily", 70_000),
]

SMALL_TOOLS = [
    ("TL-01", "Battery Sprayer 16L", "sprayer", 12, 30_000, 50_000),
    ("TL-02", "Honda Water Pump 3HP", "water_pump", 6, 35_000, 100_000),
    ("TL-03", "Knapsack Power Sprayer", "sprayer", 8, 30_000, 60_000),
    ("TL-04", "Brush Cutter", "cutter", 4, 30_000, 75_000),
]

DEFAULT_SHIFTS = [
    {"weekday": d, "starts_at": "06:00", "ends_at": "20:00"} for d in range(7)
]


async def seed_database() -> None:
    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri, tz_aware=True)
    try:
        database = client[settings.mongodb_database]
        await create_indexes(database)
        now = datetime.now(timezone.utc)

        # 1. Business settings & configurable rates
        await database.app_settings.update_one(
            {"_id": SETTINGS_ID},
            {"$setOnInsert": {**DEFAULT_SETTINGS, "updated_at": now}},
            upsert=True,
        )
        for rate in DEFAULT_RATES:
            await database.service_rates.update_one(
                {"rental_type": rate["rental_type"]},
                {"$setOnInsert": {**rate, "updated_at": now}},
                upsert=True,
            )

        # 2. Indore district conversion (explicitly configured sample factor)
        await database.district_conversions.update_one(
            {"district_key": "indore"},
            {"$setOnInsert": {
                "district": "Indore",
                "district_key": "indore",
                "bigha_acres": Decimal128(str(Decimal("0.625"))),
                "source_note": "Standard Indore region seed factor (verify locally)",
                "updated_at": now,
            }},
            upsert=True,
        )

        # 3. 40 Indore Villages
        for name, tehsil, dist in INDORE_VILLAGES:
            key = f"{name.casefold()}::indore"
            await database.villages.update_one(
                {"village_key": key},
                {"$setOnInsert": {
                    "name": name, "district": "Indore", "tehsil": tehsil,
                    "distance_from_hub_km": float(dist), "village_key": key,
                    "is_active": True, "created_at": now, "updated_at": now,
                }},
                upsert=True,
            )

        # 4. 10 Operators
        op_ids = []
        for code, name, phone, wage_type, wage_paise in OPERATORS:
            await database.operators.update_one(
                {"employee_code": code},
                {"$setOnInsert": {
                    "employee_code": code, "name": name, "phone": phone,
                    "employment_type": "permanent" if wage_type == "monthly" else "seasonal",
                    "wage_type": wage_type, "wage_rate_paise": wage_paise,
                    "is_active": True, "shifts": DEFAULT_SHIFTS,
                    "created_at": now, "updated_at": now,
                }},
                upsert=True,
            )
            op_doc = await database.operators.find_one({"employee_code": code})
            op_ids.append(op_doc["_id"])

        # 5. Initial fleet: 8 tractors, 5 seed drills, 2 combine harvesters, 2 straw reapers
        for idx, (code, name, mtype, model, mfr, reg, cost, hours) in enumerate(MACHINES):
            assigned_op = op_ids[idx % len(op_ids)]
            await database.machines.update_one(
                {"code": code},
                {"$setOnInsert": {
                    "code": code, "name": name, "machine_type": mtype,
                    "model": model, "manufacturer": mfr, "registration_number": reg,
                    "purchase_date": date(2023, 6, 1).isoformat(),
                    "purchase_cost_paise": cost, "current_meter_hours": float(hours),
                    "condition": "good", "availability_status": "available",
                    "assigned_operator_id": assigned_op,
                    "service_interval_hours": 250.0,
                    "last_service_hours": max(0.0, float(hours - 100)),
                    "next_service_due_hours": float(hours + 150),
                    "total_maintenance_cost_paise": 0,
                    "is_active": True, "created_at": now, "updated_at": now,
                }},
                upsert=True,
            )

        # 6. Small tools inventory
        for code, name, category, qty, daily_rate, deposit in SMALL_TOOLS:
            await database.tools.update_one(
                {"code": code},
                {"$setOnInsert": {
                    "code": code, "name": name, "category": category,
                    "total_quantity": qty, "available_quantity": qty, "rented_quantity": 0,
                    "daily_rate_paise": daily_rate, "deposit_paise": deposit,
                    "overdue_fee_per_day_paise": daily_rate,
                    "condition": "good", "is_active": True,
                    "created_at": now, "updated_at": now,
                }},
                upsert=True,
            )

        # 7. Default subsidy schemes (configurable percentages)
        schemes = [
            ("SMAM-2025", "Sub-Mission on Agricultural Mechanization", "Machinery", "Dept. of Agriculture & Farmers Welfare", 40.0, None, 100_000_00),
            ("MP-YANTRA", "MP Krishi Yantra Anudan", "Custom Hiring", "MP State Agriculture Dept", 40.0, None, 200_000_00),
        ]
        for code, name, cat, dept, pct, fixed, max_amt in schemes:
            await database.subsidy_schemes.update_one(
                {"code": code},
                {"$setOnInsert": {
                    "code": code, "name": name, "category": cat, "department": dept,
                    "eligibility_criteria": "Registered farmers / CHC centers in Madhya Pradesh",
                    "subsidy_type": "percentage", "subsidy_percent": pct,
                    "fixed_amount_paise": fixed, "max_amount_paise": max_amt,
                    "is_active": True, "created_at": now, "updated_at": now,
                }},
                upsert=True,
            )

        # 8. Seed dev accounts (only when phone not yet present)
        dev_users = [
            ("Dharti Admin", "9999000001", "admin123", "admin", None),
            ("Dharti Owner", "9999000002", "owner123", "owner", None),
            ("Dharti Staff", "9999000003", "staff123", "staff", None),
            ("Ramesh Patidar", "9826010001", "operator123", "operator", op_ids[0]),
        ]
        if settings.environment.lower() != "production":
            for name, phone, pw, role, op_id in dev_users:
                await database.users.update_one(
                    {"phone": phone},
                    {"$setOnInsert": {
                        "name": name, "phone": phone, "password_hash": hash_password(pw),
                        "role": role, "is_active": True, "operator_id": op_id,
                        "created_at": now, "updated_at": now,
                    }},
                    upsert=True,
                )

        # 9. Sample farmers & fields
        sample_farmers = [
            ("Harish Patel", "9826020001", "Sanwer", "Indore"),
            ("Mohan Yadav", "9826020002", "Depalpur", "Indore"),
            ("Sita Bai", "9826020003", "Mhow", "Indore"),
            ("Kailash Verma", "9826020004", "Hatod", "Indore"),
            ("Narayan Chouhan", "9826020005", "Betma", "Indore"),
        ]
        for name, mobile, village, district in sample_farmers:
            await database.farmers.update_one(
                {"mobile": mobile},
                {"$setOnInsert": {
                    "name": name, "mobile": mobile, "village": village, "district": district,
                    "preferred_language": "hindi", "created_at": now, "mobile_verified_at": None,
                }},
                upsert=True,
            )
            farmer = await database.farmers.find_one({"mobile": mobile})
            if await database.fields.count_documents({"farmer_id": farmer["_id"]}) == 0:
                await database.fields.insert_one({
                    "farmer_id": farmer["_id"], "name": f"{village} Main Plot",
                    "village": village, "district": district,
                    "area_value": Decimal128("4.0"), "area_unit": "acre",
                    "conversion_acres_per_unit": Decimal128("1"),
                    "area_acres": Decimal128("4.0"), "crop": "Soybean",
                    "created_at": now,
                })

        print("Seed completed successfully.")
        print(f"Villages: {await database.villages.count_documents({})}")
        print(f"Machines: {await database.machines.count_documents({})}")
        print(f"Operators: {await database.operators.count_documents({})}")
        print(f"Small tools: {await database.tools.count_documents({})}")
        print(f"Farmers: {await database.farmers.count_documents({})}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(seed_database())
