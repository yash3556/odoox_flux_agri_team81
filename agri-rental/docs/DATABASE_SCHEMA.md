# Dharti Agri Rentals — Complete MongoDB Schema Reference

Database configured in `backend/.env` (`MONGODB_DATABASE`).  
All monetary values are stored as **integers in paise** (`₹1,000 = 100000`).  
All timestamps are **UTC `datetime`**. All date-only fields are ISO strings (`"YYYY-MM-DD"`).  
All status / category values are **lowercase snake_case codes** (never translated text).

> **Best way to feed data:** Insert documents in the exact **dependency order** below (1 → 10), OR use `cd backend && python -m scripts.seed` for the baseline Indore dataset (40 villages, 17 machines, 10 operators, 4 tools, rates, schemes, dev users, 5 sample farmers).

---

## Dependency Order for Dataset Feeding

1. `app_settings`, `service_rates`, `district_conversions`, `villages`
2. `operators` (with weekly `shifts`) → `users` (links `operator_id` for operator role)
3. `machines` (links `assigned_operator_id`) & `tools`
4. `farmers` → `fields` (links `farmer_id`)
5. `village_travel_times`, `rainfall_records`, `operator_leaves`
6. `booking_requests` (links `farmer_id`, `field_id`, optional `group_booking_id`)
7. `reservations` (embedded inside `schedule_state` or created via `/api/v1/scheduling/reservations`) → `jobs` (links `reservation_id`, `machine_ids`, `operator_id`, `farmer_id`)
8. `bills` (links `job_id`, `farmer_id`) → `payments` (links `bill_id`) → `invoice_links`, `gateway_orders`
9. `fuel_refills`, `maintenance_records`, `incidents`, `tool_checkouts`
10. `expenses`, `operator_attendance`, `operator_wages`, `loans`, `subsidy_schemes`, `subsidy_applications`, `notification_outbox`, `documents`, `audit_logs`, `counters`

---

## 1. Configuration & Master Data

### `app_settings`
Singleton document (`_id: "default"`):
```json
{
  "_id": "default",
  "business_name": "Dharti Agri Rentals",
  "phone": "9999000001",
  "address": "Near Indore, Madhya Pradesh",
  "gst_number": null,
  "tax_percent": 0.0,
  "group_discount_percent": 0.0,
  "rainfall_threshold_mm": 100.0,
  "invoice_prefix": "DAR",
  "updated_at": "ISODate"
}
```

### `service_rates` — Unique index: `rental_type`
```json
{
  "rental_type": "tractor_rotavator | seed_drill | combine_harvester | straw_reaper | small_tool",
  "label": "Tractor + Rotavator",
  "rate_basis": "per_hour | per_acre | per_day | per_job",
  "rate_paise": 100000,
  "is_active": true,
  "updated_at": "ISODate"
}
```

### `district_conversions` — Unique index: `district_key` (lowercase)
```json
{
  "district": "Indore",
  "district_key": "indore",
  "bigha_acres": "Decimal128('0.625')",
  "source_note": "Standard Indore region factor",
  "updated_at": "ISODate"
}
```

### `villages` — Unique index: `village_key` (`"<name_lower>::<district_lower>"`)
```json
{
  "name": "Sanwer",
  "district": "Indore",
  "tehsil": "Sanwer",
  "village_key": "sanwer::indore",
  "distance_from_hub_km": 28.0,
  "sarpanch_name": null,
  "sarpanch_phone": null,
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `village_travel_times` — Unique index: `(from_key, to_key)`
```json
{
  "from_village": "Sanwer",
  "from_key": "sanwer",
  "to_village": "Depalpur",
  "to_key": "depalpur",
  "travel_minutes": 35,
  "updated_at": "ISODate"
}
```

### `rainfall_records` — Unique index: `(village_key, day)`
```json
{
  "village": "Sanwer",
  "village_key": "sanwer",
  "day": "2026-12-27",
  "rainfall_mm": 12.5,
  "source_note": "Manual gauge reading",
  "recorded_by": "ObjectId(users)",
  "recorded_at": "ISODate"
}
```

---

## 2. Users, Farmers & Fields

### `users` — Unique index: `phone`
```json
{
  "name": "Dharti Admin",
  "phone": "9999000001",
  "password_hash": "<bcrypt/pbkdf2 hash — create via hash_password()>",
  "role": "admin | staff | owner | operator",
  "operator_id": "ObjectId(operators) | null",
  "preferred_language": "en | hi",
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `farmers` — Unique index: `mobile` (10-digit Indian number)
```json
{
  "name": "Harish Patel",
  "mobile": "9826020001",
  "email": null,
  "village": "Sanwer",
  "district": "Indore",
  "state": "Madhya Pradesh",
  "address": null,
  "profile_picture_url": null,
  "preferred_language": "english | hindi",
  "mobile_verified_at": "ISODate | null",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `fields` — Index: `farmer_id`
```json
{
  "farmer_id": "ObjectId(farmers)",
  "name": "Sanwer Main Plot",
  "village": "Sanwer",
  "district": "Indore",
  "state": "Madhya Pradesh",
  "address": null,
  "area_value": "Decimal128('4.0')",
  "area_unit": "acre | bigha",
  "conversion_acres_per_unit": "Decimal128('1')",
  "area_acres": "Decimal128('4.0')",
  "crop": "Soybean",
  "soil_type": "Black soil | Clay | Loam | Red soil | Sandy | Alluvial | null",
  "irrigation_type": "Rainfed | Canal | Borewell | Drip | Sprinkler | Other | null",
  "latitude": null,
  "longitude": null,
  "notes": null,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `documents` — Indexes: `(farmer_id, uploaded_at)`, `(status, uploaded_at)`
Stores uploaded farmer verification document metadata (`status`: `pending | approved | rejected`, file stored on disk under `UPLOAD_DIRECTORY`).

---

## 3. Fleet, Operators & Small Tools

### `operators` — Unique index: `employee_code`
```json
{
  "employee_code": "OP-01",
  "name": "Ramesh Patidar",
  "phone": "9826010001",
  "employment_type": "permanent | seasonal | contract",
  "wage_type": "monthly | daily | per_hour",
  "wage_rate_paise": 1800000,
  "assigned_machine_id": "ObjectId(machines) | null",
  "shifts": [
    { "weekday": 0, "starts_at": "06:00", "ends_at": "20:00" }
  ],
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
*(`weekday`: `0 = Mon` … `6 = Sun`)*

### `operator_leaves` — Index: `(operator_id, starts_at)`
```json
{
  "operator_id": "ObjectId(operators)",
  "starts_at": "ISODate (UTC)",
  "ends_at": "ISODate (UTC)",
  "reason": "Family function",
  "created_at": "ISODate"
}
```

### `machines` — Unique index: `code`
```json
{
  "code": "TR-01",
  "name": "Mahindra 575 DI Tractor #1",
  "machine_type": "tractor | seed_drill | combine_harvester | straw_reaper | small_tool",
  "manufacturer": "Mahindra",
  "model": "575 DI XP Plus",
  "registration_number": "MP09AB1011",
  "purchase_date": "2023-06-01",
  "purchase_cost_paise": 85000000,
  "current_meter_hours": 155.0,
  "condition": "good | fair | needs_repair",
  "availability_status": "available | booked | working | maintenance | breakdown | inactive",
  "assigned_operator_id": "ObjectId(operators) | null",
  "service_interval_hours": 250.0,
  "last_service_hours": 55.0,
  "next_service_due_hours": 305.0,
  "total_maintenance_cost_paise": 0,
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `tools` — Unique index: `code`
```json
{
  "code": "TL-01",
  "name": "Battery Sprayer 16L",
  "category": "sprayer | water_pump | cutter | general",
  "total_quantity": 12,
  "available_quantity": 12,
  "rented_quantity": 0,
  "daily_rate_paise": 30000,
  "deposit_paise": 50000,
  "overdue_fee_per_day_paise": 30000,
  "condition": "good",
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `tool_checkouts` — Index: `(tool_id, status)`
```json
{
  "tool_id": "ObjectId(tools)",
  "tool_name": "Battery Sprayer 16L",
  "farmer_id": "ObjectId(farmers)",
  "farmer_name": "Harish Patel",
  "quantity": 1,
  "checkout_date": "2026-12-27",
  "expected_return_date": "2026-12-29",
  "actual_return_date": "2026-12-29 | null",
  "deposit_collected_paise": 50000,
  "rental_charge_paise": 60000,
  "overdue_charge_paise": 0,
  "damage_deduction_paise": 0,
  "deposit_refund_paise": 50000,
  "damage_notes": null,
  "status": "out | returned",
  "notes": null,
  "created_at": "ISODate"
}
```

---

## 4. Bookings, Scheduling & Jobs

### `booking_requests` — Indexes: `(farmer_id, created_at)`, `(status, created_at)`, `(group_booking_id, created_at)`
```json
{
  "source": "call | missed_call | whatsapp_voice_note | walk_in | sarpanch_group | farmer_portal",
  "farmer_id": "ObjectId(farmers) | null",
  "field_id": "ObjectId(fields) | null",
  "group_booking_id": "ObjectId(booking_requests) | null",
  "contact_name": "Harish Patel",
  "contact_mobile": "9826020001",
  "village": "Sanwer",
  "district": "Indore",
  "rental_type": "tractor_rotavator | seed_drill | combine_harvester | straw_reaper | small_tool | null",
  "requested_date": "2026-12-28",
  "reported_area_value": 4.0,
  "reported_area_unit": "acre | bigha | null",
  "crop": "Soybean",
  "group_name": null,
  "group_size": null,
  "agreed_rate_paise": null,
  "agreed_rate_basis": "per_hour | per_acre | per_day | per_job | null",
  "status": "needs_information | received | reviewed | scheduled | cancelled",
  "notes": null,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
*(Note: `agreed_rate_paise` & `agreed_rate_basis` are only allowed when `source == "sarpanch_group"` or linked to a `group_booking_id`.)*

### `schedule_state`
Internal document holding active `reservations` and FCFS queue overrides (prefer creating reservations via `POST /api/v1/scheduling/reservations` so conflict checks and travel buffers stay valid).

### `jobs` — Unique index: `reservation_id`
```json
{
  "reservation_id": "ObjectId",
  "booking_request_id": "ObjectId(booking_requests)",
  "farmer_id": "ObjectId(farmers)",
  "field_id": "ObjectId(fields) | null",
  "village": "Sanwer",
  "rental_type": "seed_drill",
  "machine_ids": ["ObjectId(machines)"],
  "operator_id": "ObjectId(operators)",
  "scheduled_starts_at": "ISODate (UTC)",
  "scheduled_ends_at": "ISODate (UTC)",
  "agreed_rate_paise": 90000,
  "agreed_rate_basis": "per_acre",
  "status": "scheduled | assigned | accepted | in_progress | awaiting_confirmation | completed | farmer_confirmed | billed | confirmation_rejected",
  "start_hour_meter": 100.0,
  "end_hour_meter": 102.5,
  "actual_area_acres": 1.9,
  "completion_photo": { "filename": "...", "media_type": "image/jpeg", "size_bytes": 12345 },
  "farmer_confirmation": { "confirmed": true, "confirmed_by": "Harish Patel", "remarks": null, "confirmed_at": "ISODate" },
  "delay_reports": [],
  "bill_id": "ObjectId(bills) | null",
  "started_at": "ISODate | null",
  "completed_at": "ISODate | null",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 5. Billing, Payments & Gateway

### `bills` — Unique index: `job_id`
```json
{
  "invoice_number": "DAR-2026-0001",
  "job_id": "ObjectId(jobs)",
  "farmer_id": "ObjectId(farmers)",
  "rental_type": "seed_drill",
  "rate_paise": 90000,
  "rate_basis": "per_acre",
  "meter_hours": null,
  "actual_area_acres": 1.9,
  "subtotal_paise": 171000,
  "extra_charges_paise": 0,
  "discount_paise": 0,
  "tax_paise": 0,
  "amount_paise": 171000,
  "paid_paise": 171000,
  "balance_paise": 0,
  "status": "draft | issued | partially_paid | paid | overdue | cancelled",
  "notes": null,
  "issued_at": "ISODate | null",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
*(Draft bills are excluded from issued revenue until `status` is `issued` / `partially_paid` / `paid`.)*

### `payments` — Index: `(bill_id, paid_at)`
```json
{
  "receipt_number": "RCP-2026-00001",
  "bill_id": "ObjectId(bills)",
  "farmer_id": "ObjectId(farmers)",
  "amount_paise": 171000,
  "method": "cash | upi | bank_transfer | online",
  "reference_number": "UTR123456789",
  "idempotency_key": "unique-key",
  "payment_date": "2026-12-27",
  "status": "pending | completed | failed | rejected",
  "gateway_payment_id": null,
  "recorded_by_id": "ObjectId(users)",
  "recorded_by_name": "Dharti Admin",
  "notes": null,
  "paid_at": "ISODate"
}
```
*(Only `status: "completed"` counts in cash collections!)*

### `invoice_links` — Unique index: `token_hash` (SHA-256)
Expiring, revocable public farmer invoice payment links.

### `gateway_orders` — Unique index: `order_id`
Razorpay order tracking and webhook idempotency records.

### `counters`
Sequential invoice/receipt number generators (`_id: "invoice_2026"`, `"receipt_2026"`, `seq: int`).

---

## 6. Fuel, Maintenance, Incidents & Finance

### `fuel_refills` — Indexes: `(machine_id, refilled_at)`, `(job_id, refilled_at)`
```json
{
  "machine_id": "ObjectId(machines)",
  "job_id": "ObjectId(jobs) | null",
  "liters": 10.0,
  "cost_paise": 90000,
  "hour_meter": 155.0,
  "source_note": "HP Pump Sanwer",
  "refilled_at": "ISODate",
  "recorded_by": "ObjectId(users)"
}
```

### `maintenance_records` — Index: `(machine_id, created_at)`
```json
{
  "machine_id": "ObjectId(machines)",
  "machine_code": "TR-01",
  "work_type": "scheduled_service | repair | inspection | parts_replacement",
  "description": "Oil and filter change",
  "mechanic_name": "Shyam Mistri",
  "spare_parts": "Oil filter",
  "cost_paise": 50000,
  "service_date": "2026-12-27",
  "status": "scheduled | in_progress | completed",
  "created_at": "ISODate"
}
```

### `incidents` — Index: `(machine_id, status)`
```json
{
  "machine_id": "ObjectId(machines)",
  "machine_code": "TR-01",
  "incident_type": "breakdown | stuck_in_field | hydraulic_leak | electrical | accident | other",
  "severity": "low | medium | high | critical",
  "location": "Sanwer",
  "description": "Hydraulic hose burst",
  "affected_reservation_ids": [],
  "status": "open | in_progress | resolved | closed",
  "recovery_notes": null,
  "created_at": "ISODate"
}
```

### `expenses` — Index: `expense_date`
```json
{
  "category": "fuel | maintenance | spare_parts | salary | loan_emi | insurance | office | other",
  "description": "Monthly diesel bulk purchase",
  "amount_paise": 30000000,
  "expense_date": "2026-12-27",
  "machine_id": "ObjectId(machines) | null",
  "vendor": "IndianOil Depot",
  "payment_method": "cash | upi | bank_transfer",
  "created_at": "ISODate"
}
```

### `operator_attendance` — Unique index: `(operator_id, day)`
```json
{
  "operator_id": "ObjectId(operators)",
  "day": "2026-12-27",
  "status": "present | half_day | absent | leave",
  "hours_worked": 8.0,
  "updated_at": "ISODate"
}
```

### `operator_wages` — Index: `(operator_id, period)`
```json
{
  "operator_id": "ObjectId(operators)",
  "operator_name": "Ramesh Patidar",
  "period": "2026-12",
  "days_worked": 26,
  "earned_paise": 1800000,
  "advance_paise": 200000,
  "paid_paise": 1000000,
  "outstanding_paise": 600000,
  "status": "pending | partially_paid | paid",
  "created_at": "ISODate"
}
```

### `loans` — Index: `(status, created_at)`
```json
{
  "lender_name": "SBI Agri Branch Indore",
  "machine_id": "ObjectId(machines) | null",
  "principal_paise": 50000000,
  "annual_interest_rate": 9.5,
  "tenure_months": 36,
  "emi_amount_paise": 1601648,
  "paid_emis": 4,
  "remaining_balance_paise": 45000000,
  "start_date": "2026-08-01",
  "status": "active | closed",
  "created_at": "ISODate"
}
```

---

## 7. Subsidies & System Collections

### `subsidy_schemes` — Unique index: `code`
```json
{
  "code": "SMAM-2025",
  "name": "Sub-Mission on Agricultural Mechanization",
  "category": "Machinery",
  "department": "Dept. of Agriculture & Farmers Welfare",
  "eligibility_criteria": "Registered farmers / CHC centers",
  "subsidy_type": "percentage | fixed",
  "subsidy_percent": 40.0,
  "fixed_amount_paise": null,
  "max_amount_paise": 10000000,
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

### `subsidy_applications` — Index: `(status, created_at)`
```json
{
  "scheme_id": "ObjectId(subsidy_schemes)",
  "scheme_name": "Sub-Mission on Agricultural Mechanization",
  "reference_number": "MP-SUB-2026-001",
  "beneficiary_type": "business | farmer",
  "beneficiary_name": "Dharti Agri Rentals",
  "farmer_id": "ObjectId(farmers) | null",
  "machine_id": "ObjectId(machines) | null",
  "purchase_cost_paise": 85000000,
  "claimed_amount_paise": 10000000,
  "approved_amount_paise": 10000000,
  "received_amount_paise": 0,
  "pending_amount_paise": 10000000,
  "status": "draft | submitted | under_review | approved | rejected | amount_received",
  "application_date": "2026-12-01",
  "approval_date": "2026-12-15 | null",
  "payment_date": null,
  "rejection_reason": null,
  "notes": null,
  "created_at": "ISODate"
}
```

### `notification_outbox` — Indexes: `(created_at)`, `(recipient_mobile, created_at)`
Stores notification previews (`event_type`, `recipient_mobile`, `language`, `channel`, `message`, `whatsapp_url`, `delivery_status`, `related_entity_type`, `related_entity_id`, `created_at`).

### `audit_logs` — Index: `created_at`
Immutable audit history (`action`, `entity_type`, `entity_id`, `summary`, `actor_id`, `actor_name`, `actor_role`, `created_at`).

### `otp_challenges` & `otp_rate_limits`
Temporary OTP verification & rate-limiting collections (auto-expire after `172800s` / 48 hours via TTL index).
