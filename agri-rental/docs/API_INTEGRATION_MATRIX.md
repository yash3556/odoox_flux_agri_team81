# Dharti Agri Rentals — API Integration Matrix

All API routes are mounted under `/api/v1` (except `GET /health`).  
**Last updated:** 2026-12-26 (Phase 1 Initial Audit)

| Module | Method | Endpoint | Backend Roles | Frontend Caller / Screen | Integration Status |
| --- | --- | --- | --- | --- | --- |
| Health | GET | `/health` | Public | None | Backend only |
| Auth | POST | `/auth/login` | Public | `api/auth.js` → `LoginPage` | Integrated (admin/staff only) |
| Auth | GET | `/auth/me` | Authenticated | `api/auth.js` → `AuthContext` | Integrated |
| Auth | POST | `/auth/otp/request` | Public | `api/auth.js` → `LoginPage` | Integrated (uncommitted farmer flow) |
| Auth | POST | `/auth/otp/verify` | Public | `api/auth.js` → `LoginPage` | Integrated (uncommitted farmer flow) |
| Farmers | POST | `/farmers` | admin, staff | `api/farmers.js` → `FarmersScreen` | Integrated |
| Farmers | GET | `/farmers/lookup` | admin, staff | `api/farmers.js` → `FarmersScreen` | Integrated |
| Farmers | GET | `/farmers/me/dashboard` | farmer | `FarmerDashboard` (uncommitted) | Integrated (flag scope) |
| Farmers | GET/PATCH | `/farmers/me/profile` | farmer | `ProfilePage` (uncommitted) | Integrated (flag scope) |
| Farmers | POST | `/farmers/me/fields` | farmer | `FieldsPage` (uncommitted) | Integrated (flag scope) |
| Fields | PUT/GET | `/district-conversions/{district}` | admin, staff | None | **Backend only** |
| Fields | POST/GET | `/farmers/{farmer_id}/fields` | admin, staff | `api/farmers.js` → `FarmersScreen` | Partially integrated (GET unused standalone) |
| Fields | GET/PATCH/DELETE | `/farmers/me/fields[/{field_id}]` | farmer | `FieldsPage` (uncommitted) | Integrated (flag scope) |
| Bookings | POST | `/booking-requests` | admin, staff | `api/bookings.js` → `BookingsScreen` | Integrated |
| Bookings | POST | `/booking-requests/me` | farmer | `FarmerDashboard` (uncommitted) | Integrated (flag scope) |
| Bookings | GET | `/booking-requests` | admin, staff | `BookingsScreen`, `DashboardOverview` | Integrated |
| Bookings | PATCH | `/booking-requests/{request_id}` | admin, staff | `CompleteRequestForm` | Integrated (bug: overwrites blanks with null) |
| Documents | POST | `/documents/farmers/{farmer_id}` | admin, staff | None | **Backend only** |
| Documents | GET | `/documents` | admin, staff | None | **Backend only** |
| Documents | PATCH | `/documents/{document_id}/review` | admin, staff | None | **Backend only** |
| Documents | GET | `/documents/{document_id}/content` | admin, staff | None | **Backend only** |
| Machines | POST | `/machines` | admin, staff | None | **Backend only** |
| Machines | GET | `/machines` | admin, staff | `ReservationPanel`, `FarmerDashboard` | Partially integrated (no management screen) |
| Machines | PATCH | `/machines/{machine_id}` | admin, staff | None | **Backend only** |
| Operators | POST | `/operators` | admin, staff | None | **Backend only** |
| Operators | GET | `/operators` | admin, staff | `JobsScreen`, `CalendarPanel`, `ReservationPanel` | Partially integrated (no management screen) |
| Operators | PATCH | `/operators/{operator_id}` | admin, staff | None | **Backend only** |
| Operators | PUT | `/operators/{operator_id}/shifts` | admin, staff | None | **Backend only** |
| Operators | POST | `/operators/{operator_id}/leave` | admin, staff | None | **Backend only** |
| Operators | GET | `/operators/{operator_id}/leave` | admin, staff | `CalendarPanel` | Integrated (read-only) |
| Scheduling | GET | `/scheduling/queue` | admin, staff | `QueuePanel`, `DashboardOverview` | Integrated |
| Scheduling | POST | `/scheduling/queue/{request_id}/override` | admin | `QueuePanel` | Integrated (raw ID input) |
| Scheduling | POST | `/scheduling/reservations` | admin, staff | `ReservationPanel` | Integrated (raw ID inputs) |
| Scheduling | GET | `/scheduling/reservations` | admin, staff | `ReservationPanel` | Integrated |
| Scheduling | GET | `/scheduling/calendar/day` | admin, staff | `CalendarPanel` | Partially integrated (hides details) |
| Scheduling | GET | `/scheduling/calendar/week` | admin, staff | None | **Backend only** |
| Scheduling | PUT/GET | `/scheduling/rainfall[/{village}/{day}]` | admin, staff | `RainfallPanel` | Integrated |
| Scheduling | POST | `/scheduling/reservations/{id}/reschedule` | admin, staff | `RescheduleForm` | Integrated (raw ID inputs) |
| Travel | GET | `/village-travel-times` | admin, staff | `TravelPanel` | Integrated (read-only) |
| Travel | GET | `/village-travel-times/{from}/{to}` | admin, staff | None | **Backend only** |
| Travel | PUT | `/village-travel-times/{from}/{to}` | admin | None | **Backend only** |
| Jobs | POST | `/jobs` | admin, staff | `CreateJobForm` | Integrated (raw ID input) |
| Jobs | GET | `/jobs` | admin, staff | `JobsScreen` | Integrated |
| Jobs | GET | `/jobs/operator/{operator_id}` | admin, staff | `JobsScreen` | Integrated (no operator ownership authz) |
| Jobs | GET | `/jobs/{job_id}` | admin, staff | None | **Backend only** |
| Jobs | PATCH | `/jobs/{job_id}/start` | admin, staff | `JobActions` | Integrated |
| Jobs | PATCH | `/jobs/{job_id}/readings` | admin, staff | `JobActions` | Integrated |
| Jobs | POST | `/jobs/{job_id}/completion-photo` | admin, staff | `JobActions` | Integrated |
| Jobs | GET | `/jobs/{job_id}/completion-photo` | admin, staff | None | **Backend only** |
| Jobs | PATCH | `/jobs/{job_id}/farmer-confirmation` | admin, staff | `JobActions` | Integrated (manual, non-OTP) |
| Jobs | POST | `/jobs/{job_id}/complete` | admin, staff | `JobActions` | Integrated |
| Billing | GET | `/billing/bills` | admin, staff | `BillingScreen` | Integrated (read-only) |
| Billing | GET | `/billing/bills/{bill_id}` | admin, staff | `BillDetails` | Integrated (read-only) |
| Fuel | POST | `/fuel/refills` | admin, staff | `FuelPanel` | Integrated (buried in JobCard) |
| Fuel | GET | `/fuel/refills` | admin, staff | `FuelPanel` | Integrated (buried in JobCard) |
| Notifications | GET | `/notifications/outbox` | admin, staff | `NotificationsScreen` | Integrated (read-only) |

## Planned APIs (Not Yet Implemented)
- `/users` — Manage admin, staff, owner, operator user accounts
- `/villages` — Village directory CRUD & village stats
- `/settings` — Configurable service rates, tax config, rainfall threshold, business profile
- `/audit-logs` — Audit trail query
- `/farmers` (GET list/search/paginate), `/farmers/{id}` (GET/PATCH), `/fields/{id}` (GET/PATCH/DELETE)
- `/machines/{id}` (GET detail, status changes, history, utilization, documents/photos, deactivate)
- `/operators/{id}` (GET detail, shifts GET, attendance, advances, wages, performance)
- `/jobs/{id}` (accept, delay, breakdown, dispute, OTP confirmation link)
- `/billing/invoices` (create/edit draft, issue, discounts/taxes/deposits, PDF download) & `/payments` (record, receipts, reminders)
- `/subsidies/schemes` & `/subsidies/applications`
- `/tools` (inventory, checkouts, returns, damage assessment, deposit settlement)
- `/maintenance` (scheduled service, work orders, spare parts, costs)
- `/incidents` (breakdown/stuck-machine reports, downtime, replacement assignment, reschedule)
- `/expenses`, `/payroll`, `/loans` (loans & EMI schedules)
- `/analytics/*` (admin summary, owner P&L, machine profitability, utilization, receivables, village dues, seasonal reports)
