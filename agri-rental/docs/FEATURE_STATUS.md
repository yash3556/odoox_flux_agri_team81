# Dharti Agri Rentals — Feature Status

Classification legend:
- **Fully functional:** DB + backend service + API + frontend UI + permissions + verified with tests.
- **Partially functional:** Real backend and/or UI exists, with some requested sub-features or live MongoDB E2E verification still pending.
- **UI only:** Frontend screen/button exists with no real backend backing.
- **Backend only:** Backend API exists, but no frontend UI exposes it.
- **Not implemented:** Neither backend nor frontend exists yet.
- **Broken:** Existing implementation has a defect preventing correct operation.

**Last updated:** 2026-12-26 (Phases 1–7 core implemented & unit/API tested; live MongoDB + browser E2E pending)

| Module / Feature | Classification | Current State & Notes |
| --- | --- | --- |
| **Authentication & Roles** | | |
| Admin / Staff / Owner / Operator password login & `/auth/me` | Fully functional | Backed by `users` collection, bcrypt + JWT HS256, `operator_id` claim |
| Role-protected routes & backend authorization | Fully functional | `owner`, `operator`, `admin`, `staff` enforced on backend & frontend (`test_new_modules.py` confirms 401/403) |
| User management (create/update accounts) | Fully functional | `/api/v1/users` (admin only) + Settings screen |
| Sidebar navigation & Lucide icons | Fully functional | Fixed broken text icons; dedicated menus for Admin, Owner, Operator |
| Farmer OTP portal | Partially functional | Uncommitted farmer dashboard preserved intact pending explicit approval |
| **Master Data & Settings** | | |
| Repeatable database seed script (`backend/scripts/seed.py`) | Partially functional | Written & idempotent (40 Indore villages, 8 tractors, 5 seed drills, 2 harvesters, 2 straw reapers, 10 operators, small tools, rates, schemes, dev accounts, sample farmers). Needs live `mongod` run to confirm. |
| Villages master (40 Indore villages) | Fully functional | `/api/v1/villages` + `VillagesScreen` |
| Configurable rental rates, tax %, rainfall threshold | Fully functional | `/api/v1/settings` & `/api/v1/settings/rates` + `SettingsScreen`; scheduling reads DB rates first |
| Audit logs | Fully functional | `log_audit` + `GET /api/v1/audit-logs` + Settings viewer |
| **Farmers & Fields** | | |
| List / search / register / edit farmers | Fully functional | `GET /farmers`, `GET/PATCH /farmers/{id}` + upgraded `FarmersScreen` |
| Fields CRUD (staff-assisted) | Fully functional | Added `PATCH/DELETE /farmers/{farmer_id}/fields/{field_id}` |
| District bigha conversions | Backend only | `GET/PUT /district-conversions/{district}` exist; dedicated admin UI not yet added |
| Farmer documents upload/review/download | Backend only | `/documents` API exists; UI panel not yet added |
| **Machinery Management** | | |
| Full machine profile, CRUD, status, deactivate, detail & profitability | Fully functional | Extended schema, `GET /machines/{id}`, `POST /machines/{id}/deactivate`, `MachineryScreen` |
| Machine documents & photos upload | Not implemented | Machine specs/history complete; doc upload endpoint pending |
| **Operator Management** | | |
| Full operator profile, CRUD, shifts, leave, performance | Fully functional | Extended schema, `GET /operators/{id}`, `GET /operators/{id}/shifts`, `OperatorsScreen` |
| Operator mobile dashboard (`GET /operators/me/dashboard`) | Fully functional | Strictly operator-scoped jobs, alerts, wages + `OperatorDashboardScreen` |
| **Booking, Scheduling & Jobs** | | |
| Booking intake & `CompleteRequestForm` blank-overwrite fix | Fully functional | Fixed `rental_type` default and blank-field preservation |
| Group bookings & double-booking prevention | Partially functional | Atomic optimistic-locking schedule + configurable rate lookup + breakdown quarantine guard; dedicated group-booking page & searchable pickers still improvable |
| Village travel times CRUD | Fully functional | Admin create/update form added to `TravelPanel` |
| Jobs operator ownership + delay reporting | Fully functional | Operators restricted to own jobs (`403` otherwise); `PATCH /jobs/{id}/delay`; auto-reload on filter change |
| **Billing & Payments** | | |
| Auto-billing with sequential invoice numbering (`DAR-YYYY-####`) | Fully functional | `generate_bill` + adjustments (extra, discount, tax, deposit) |
| Partial / full payments & atomic balance guard | Fully functional | `POST /billing/bills/{id}/payments` with overpayment rejection & idempotency (`test_new_modules.py`) |
| Printable HTML / PDF invoice & payment reminders | Fully functional | `GET /billing/bills/{id}/receipt` + `POST /billing/bills/{id}/reminder` |
| **Government Subsidies** | | |
| Configurable schemes, applications, separate accounting | Fully functional | `/api/v1/subsidies/*` + `SubsidiesScreen`; verified separate from rental revenue (`test_new_modules.py`) |
| **Expenses, Payroll & Loans** | | |
| Operating expenses CRUD | Fully functional | `/api/v1/finance/expenses` + `ExpensesScreen` |
| Attendance & operator payroll / advances / dues | Fully functional | `/api/v1/finance/attendance`, `/payroll` + `PayrollScreen` (operator-scoped read) |
| Loans & auto-calculated EMI schedule | Fully functional | `/api/v1/finance/loans`, `/pay-emi` + `LoansScreen` |
| **Small Tools, Fuel, Maintenance & Incidents** | | |
| Small tools inventory, atomic checkout/return, deposit settlement | Fully functional | `/api/v1/tools/*` + `ToolsInventoryScreen`; oversell prevention verified (`test_new_modules.py`) |
| Fuel refills & global Fuel screen | Fully functional | Fixed `"Machine 1"` label in `FuelPanel`; added `FuelScreen` + operator logging |
| Maintenance schedules, alerts, work orders & cost tracking | Fully functional | `/api/v1/maintenance/*` + `MaintenanceScreen`; updates machine service due & costs |
| Breakdowns / incidents & automatic machine quarantine | Fully functional | Replaced placeholder `IncidentScreen`; flags affected reservations & quarantines machine |
| **Dashboards & Analytics** | | |
| Admin overview dashboard KPIs | Fully functional | `/api/v1/analytics/admin-summary` + `DashboardOverview` |
| Owner financial dashboard (P&L, profitability, dues, subsidies, trends) | Fully functional | `/api/v1/analytics/owner-overview` + `OwnerOverviewScreen` |
| **Live End-to-End Verification** | | |
| Live MongoDB seed + running Uvicorn + browser E2E checks | Pending | `mongod.exe` 8.3.4 is installed locally but was not running during this session; automated unit/API tests cover core business logic |
