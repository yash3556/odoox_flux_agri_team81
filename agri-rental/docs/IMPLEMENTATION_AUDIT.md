# Dharti Agri Rentals — Implementation Audit

**Audit Date:** 2026-12-26  
**Repository:** `c:\agri_culture_odoo\agri-rental`  
**Stack:** FastAPI + PyMongo (AsyncMongoClient) + MongoDB 8.x | React 19 + Vite 7 + React Router 7 + Vitest

---

## 1. Executive Summary

The repository already has a solid **Scenario 1–3 backend core** (farmer intake, fields & bigha conversion, booking requests, documents, machines, operators, FCFS scheduling, travel buffers, manual rainfall tracking, jobs, fuel refills, basic auto-billing, Hindi WhatsApp click-to-chat notification outbox) and **72 passing backend tests** plus **14 passing frontend tests** and a **clean Vite production build**.

However, **significant gaps and defects** separate the current repo from the required Dharti Agri Rentals system:

1. **Roles & Auth mismatch:** Backend supports `admin`, `staff`, and (via uncommitted changes) `farmer`. Required roles `owner` and `operator` do not exist anywhere in auth, permissions, or UI.
2. **Uncommitted Farmer Portal conflict:** The working tree contains 23 modified files and untracked `FarmerDashboard`, `farmer/ProfilePage`, `farmer/FieldsPage`, and `farmer/FieldDetailsPage` components backed by OTP JWT login. The business specification explicitly states farmer access is staff-assisted only (no full authenticated Farmer dashboard unless approved). These existing changes are preserved untouched pending explicit approval, and flagged here.
3. **Empty seed script:** `backend/scripts/seed.py` is 0 bytes. Initial inventory (8 tractors, 5 seed drills, 2 combine harvesters, 2 straw reapers, 10 operators, 40 villages, configurable rates, small tools, sample farmers) is not seeded.
4. **Hardcoded rates & thresholds:** `STANDARD_RATES` are hardcoded in `backend/app/modules/scheduling/reservation_checks.py` (`tractor_rotavator`: ₹1,000/hr, `seed_drill`: ₹900/acre, `combine_harvester`: ₹2,000/acre). `straw_reaper` and `small_tool` are missing. Rainfall threshold (`100.0` mm) is hardcoded in both `rainfall_service.py` and `calendar_service.py`.
5. **Major missing modules:** Villages master, configurable Rates/Settings, Audit Logs, Payments/Receipts/PDF Invoices, Government Subsidies, Small Tools Inventory, Maintenance & Breakdowns/Incidents, Expenses, Operator Attendance/Payroll/Advances, Loans & EMI, Owner Analytics & Financial Reports.
6. **Shallow Machinery & Operator models:** Machines only store `code`, `name`, `machine_type`, `is_active`. Operators only store `employee_code`, `name`, `is_active`, `shifts`.
7. **Broken / incomplete UI & navigation:** Missing dedicated routes/pages for Machinery, Operators, Villages, Group Bookings, Tools Inventory, Fuel, Maintenance, Billing Payments, Expenses, Subsidies, Payroll, Loans & EMI, Reports, Settings, Owner Dashboard, and Operator Mobile Dashboard. Plus concrete UI bugs listed below.
8. **Local runtime status:** Python 3.13.6, Node v22.20.0, npm 10.9.3, and `mongod.exe` 8.3.4 are installed. Docker is not installed. No MongoDB server was running on `localhost:27017` during the audit, so existing backend tests use in-memory fakes.

---

## 2. Backend Architecture Inspection

### Core Files
| File | Status | Notes |
| --- | --- | --- |
| `backend/app/main.py` | Working | Registers 12 routers under `/api/v1` + `/health`. Missing `CORSMiddleware` (relies on Vite proxy). Bootstraps `admin`/`staff` from env. |
| `backend/app/core/config.py` | Working | Pydantic Settings reading `backend/.env`. Validates production secrets. |
| `backend/app/core/database.py` | Working | Creates MongoDB indexes for 14 collections. Uses `AsyncMongoClient`. |
| `backend/app/core/permissions.py` | Partial | Supports `admin`, `staff`, `farmer`. Missing `owner` and `operator` roles and ownership helpers. |
| `backend/app/core/security.py` | Working | bcrypt + SHA-256 pre-hash, HS256 JWT. |
| `backend/scripts/seed.py` | **Empty** | 0 bytes. Needs safe, repeatable seed implementation. |

### Backend Modules
| Module | Lines (service/router) | Status | Key Gaps |
| --- | --- | --- | --- |
| `auth` | `service.py` (30), `otp_service.py` (185) | Partial | Only `admin`/`staff` password login; no `owner`/`operator` login; no user management API. OTP verify mints `farmer` JWT (uncommitted scope conflict). |
| `farmers` | `service.py` (136), `router.py` (91) | Partial | Has `POST /farmers`, `GET /farmers/lookup`, plus farmer `/me/*`. Missing `GET /farmers` (list/search/paginate), `GET/PATCH /farmers/{id}`, delete/deactivate. |
| `fields` | `service.py` (143), `field_management.py` | Partial | Has district bigha conversions and farmer field CRUD. Missing staff `GET/PATCH/DELETE /fields/{field_id}` and village linkage. |
| `bookings` | `service.py` (260), `router.py` (70) | Partial | Good intake validation, group parent linking, outbox notification. Missing booking cancel, estimated price calculation, search/filter by status/village/date, `total` pagination count, and file exceeds 250 lines. |
| `documents` | `service.py` (214), `router.py` (70) | Working (Backend only) | Magic-byte validation (JPG/PNG/PDF, 5MB limit), review workflow, safe download. **No frontend UI connects to it.** |
| `machines` | `service.py` (79), `router.py` (44) | Partial (Backend only) | Only `code`, `name`, `machine_type`, `is_active`. Missing detail endpoint, specs, purchase cost, meter hours, status (`available`/`booked`/`working`/`maintenance`/`breakdown`), assigned operator, service interval, costs, history, docs/photos. **No frontend management page.** |
| `operators` | `service.py` (124), `router.py` (88) | Partial (Backend only) | Only `employee_code`, `name`, `is_active`, `shifts`, `leave`. Missing `GET /operators/{id}`, `GET /operators/{id}/shifts`, contact, employment, wage structure, attendance, advances, assigned machine, user link, performance. **No frontend management page.** |
| `scheduling` | 10 files | Partial | Atomic optimistic-locking schedule state, FCFS queue, overrides, shift/leave checks, travel buffers, manual rainfall (fixed 100mm), manual reschedule. Hardcoded `STANDARD_RATES`; missing rainfall threshold config, weather info, auto-reschedule on breakdown, reschedule history API exposure. |
| `jobs` | `service.py` (474), `router.py` (133) | Partial | Good meter/photo/confirmation flow, but `service.py` is 474 lines. Missing `pending`/`assigned`/`accepted`/`billed` states, operator ownership enforcement, delay/breakdown/dispute reporting, OTP confirmation link, audit history. |
| `billing` | `service.py` (131), `router.py` (30) | Partial | Auto-generates single bill doc on job completion. Missing invoice numbering, configurable rate lookup, discounts/group discounts/taxes/deposits, draft→issued→partially_paid→paid lifecycle, PDF generation, payments, receipts, reminders. |
| `fuel` | `service.py` (98), `router.py` (31) | Partial | Basic refill create/list. Missing operator association, receipt upload, fuel consumption summary/report per machine, global Fuel screen. |
| `notifications` | `service.py` (123), `router.py` (23) | Partial | Hindi WhatsApp click-to-chat previews stored in `notification_outbox`. Missing booking/invoice/payment reminder/breakdown notification triggers, manual send/create, retry status tracking. |

### Missing Backend Modules
- `users` (staff/owner/operator user accounts & admin management)
- `villages` (40 Indore villages master + stats)
- `settings` / `rates` (configurable service rates, tax config, rainfall threshold, business info)
- `audit` (centralized audit log collection + query endpoint)
- `payments` (partial/full payments, cash/UPI/bank/online-verified, receipts, outstanding balance)
- `subsidies` (schemes + applications + approval/receipt tracking separate from rental revenue)
- `tools` (small tools catalog, stock, checkouts, returns, damage photos, deposits, refunds, overdue fees)
- `maintenance` (scheduled service, work orders, mechanics, spare parts, costs)
- `incidents` / `breakdowns` (breakdown reports, downtime, machine quarantine, replacement assignment, reschedule)
- `finance` (`expenses`, `payroll`/attendance/wages/advances, `loans`/EMI schedules)
- `analytics` / `reports` (Admin KPIs, Owner P&L, machine profitability, utilization, village dues, receivables, seasonal reports)

---

## 3. Frontend Architecture Inspection

### Routes in `frontend/src/App.jsx`
- `/` — `LandingPage.jsx` (public marketing page; static prices/images, 357 lines, `landing.css` 1073 lines)
- `/login` — `LoginPage.jsx` (Staff login + uncommitted Farmer OTP login)
- `/app` — `DashboardOverview.jsx` (only 3 KPIs + queue table; missing farmer/machine/job/invoice/incident KPIs)
- `/app/farmer`, `/app/farmer/profile`, `/app/farmer/fields`, `/app/farmer/fields/:fieldId` — Uncommitted Farmer Portal
- `/app/farmers` — `FarmersScreen.jsx` (lookup + register + add field only; no list, no edit, no docs, no district conversions)
- `/app/bookings` — `BookingsScreen.jsx` (intake form + table; no group booking page, no pagination, raw ID inputs)
- `/app/scheduling` — `SchedulingScreen.jsx` (tabs: Calendar, FCFS queue, Rainfall, Reservations, Travel times)
- `/app/jobs` — `JobsScreen.jsx` (filter + create job + job cards with fuel panel & bill details)
- `/app/billing` — `BillingScreen.jsx` (read-only bill table; notice banner admits payments unavailable)
- `/app/notifications` — `NotificationsScreen.jsx` (read-only Hindi WhatsApp preview outbox)
- `/app/incidents` — `IncidentScreen.jsx` (placeholder "Coming soon" screen)

### Concrete Frontend Bugs & Defects Found
| # | Location | Defect |
| --- | --- | --- |
| 1 | `frontend/src/components/AppLayout.jsx` | Admin/staff sidebar renders raw strings `"grid"`, `"users"`, `"calendar"`, `"clock"`, `"briefcase"`, `"receipt"`, `"bell"`, `"alert"` as text instead of Lucide icons. |
| 2 | `frontend/src/components/booking/CompleteRequestForm.jsx` | `rental_type` select does not set `defaultValue={request.rental_type}`. Submitting blank fields sends `null`, which can wipe existing values on PATCH. |
| 3 | `frontend/src/screens/BookingsScreen.jsx` | Raw text inputs for `farmer_id` and `field_id` instead of searchable selectors. Rate inputs appear for non-group bookings, causing backend `422` errors. |
| 4 | `frontend/src/components/scheduling/ReservationPanel.jsx` | Raw `booking_request_id` and comma-separated `machine_ids` inputs; machine IDs dumped as a plain hint string; operator `<Select>` lacks `required`. |
| 5 | `frontend/src/components/scheduling/RescheduleForm.jsx` | Raw `machine_ids` and `operator_id` inputs; `starts_at`/`ends_at` not prefilled from existing reservation. |
| 6 | `frontend/src/components/scheduling/CalendarPanel.jsx` | Shows only `"X free window(s)"` count without actual times or reservations. No operator shift editor or leave creation UI. |
| 7 | `frontend/src/components/scheduling/TravelPanel.jsx` | Read-only. Backend `PUT /village-travel-times/{from}/{to}` is not wired to any form. |
| 8 | `frontend/src/screens/JobsScreen.jsx` | `useEffect` does not re-fetch when `operatorId` or `day` changes. `CreateJobForm.jsx` asks for raw `reservation_id`. |
| 9 | `frontend/src/components/jobs/FuelPanel.jsx` | Machine selector shows `"Machine 1"`, `"Machine 2"` instead of machine code/name. |
| 10 | `frontend/src/components/DashboardOverview.jsx` | Hardcoded `"Good morning"` greeting regardless of time of day; missing most required KPIs. |
| 11 | `frontend/src/screens/IncidentScreen.jsx` | Placeholder page ("Coming soon") with no backend or interactive controls. |
| 12 | `frontend/src/components/LoginPage.jsx` | Uncommitted Farmer OTP tab conflicts with staff-assisted scope; no Owner or Operator login redirect logic. |
| 13 | `frontend/src/components/AppLayout.jsx` | No role-based navigation menus for `admin`, `owner`, `operator`. No mobile bottom/responsive optimization for operators. |

---

## 4. Baseline Verification Results

| Check | Command | Result |
| --- | --- | --- |
| Backend tests | `cd backend && python -m pytest -q` | **72 passed, 1 warning** (`InsecureKeyLengthWarning` in `test_otp.py`, 8.45s) |
| Frontend tests | `cd frontend && npm test` | **9 files, 14 tests passed** (14.83s) |
| Frontend build | `cd frontend && npm run build` | **Succeeded** (`dist/` built in 10.91s, 2317 modules) |
| MongoDB live check | `pymongo` ping to `localhost:27017` | **Not running** (`ServerSelectionTimeoutError`); `mongod.exe` 8.3.4 is installed locally |
| Git working tree | `git status` | 23 modified files + untracked farmer dashboard files present before audit |

---

## 5. Risks & Important Notes

- **Existing uncommitted changes:** Do not discard the user's uncommitted Farmer portal edits without explicit approval. New Admin/Owner/Operator functionality should be added cleanly alongside them, and we should clearly flag the scope decision about Farmer login vs staff-assisted-only mode.
- **No replica set required:** Existing `schedule_state` uses atomic single-document optimistic locking (`version` field) for double-booking prevention. Keep this pattern for standalone MongoDB compatibility while wrapping financial/inventory updates in atomic conditional updates (`find_one_and_update` with preconditions) and idempotency keys.
- **File size rule:** Target `< 250` lines per changed/new source file. `jobs/service.py` (474 lines), `bookings/service.py` (260 lines), and `LandingPage.jsx` (357 lines) already exceed this; split them cleanly when modifying.
- **Security:** `backend/.env` is present in the workspace (gitignored); never commit or expose secret values. Replace default dev JWT/OTP secrets in production.
