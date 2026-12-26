# Dharti Agri Rentals — Phased Implementation Plan

**Created:** 2026-12-26  
**Goal:** Evolve the existing repository cleanly (preserving working APIs, tests, and architecture) into a complete, tested, role-based Agricultural Machinery Rental Management System.

## Cross-Cutting Engineering Standards
- Preserve existing `/api/v1` routes; extend backward-compatibly or document migrations.
- Keep source files focused and under ~250 lines where practical.
- Use MongoDB collections with explicit indexes and safe atomic/conditional updates for scheduling, payments, and inventory.
- Enforce role permissions (`admin`, `staff`, `owner`, `operator`) strictly in FastAPI dependencies — never rely solely on hidden UI links.
- Add centralized audit logs (`audit_logs` collection) for financial, status, assignment, and config mutations.
- Never hardcode service rates, subsidy percentages, inventory limits, or rainfall threshold in business logic.
- All frontend navigation items must open real, API-driven pages with loading, empty, success, and error states, responsive on desktop and mobile.
- Keep all uncommitted Farmer portal files intact unless the user directs otherwise; do not expand Farmer authenticated dashboard scope.

## Phases

### Phase 1: Complete Audit, Auth/Roles Repair, Core Master Data & Navigation
- **Backend:**
  - Add `owner` and `operator` roles to `permissions.py` and `auth/service.py` (with `operator_id` link on `users`).
  - Add `CORSMiddleware` configured via `settings.cors_origins`.
  - Add `users` module (admin-only list/create/update/deactivate for staff/owner/operator accounts).
  - Add `audit` helper + `GET /audit-logs` (admin/owner).
  - Add `villages` module (CRUD + search + pagination).
  - Add `settings` module (configurable service rates for `tractor_rotavator`, `seed_drill`, `combine_harvester`, `straw_reaper`, `small_tool`, tax %, rainfall threshold, business profile).
  - Add `GET /farmers` (list/search/paginate), `GET /farmers/{id}`, `PATCH /farmers/{id}`, staff `PATCH/DELETE /fields/{id}`.
  - Implement repeatable, idempotent `backend/scripts/seed.py` (40 Indore villages, 8 tractors, 5 seed drills, 2 combine harvesters, 2 straw reapers, 10 operators, small tools, configurable rates, default admin/owner/staff/operator accounts for dev, sample farmers & fields).
- **Frontend:**
  - Fix `AppLayout.jsx` sidebar icons (Lucide icons), add clean role-based navigation menus for `admin`, `owner`, and `operator` with responsive mobile drawer.
  - Fix `ProtectedRoute.jsx` and `LoginPage.jsx` redirects per role (`admin`/`staff` → `/app`, `owner` → `/owner`, `operator` → `/operator`).
  - Add real `VillagesScreen`, `SettingsScreen` (rates/conversions/thresholds), upgraded `FarmersScreen` (list/search/edit/fields/docs/conversions), upgraded `DashboardOverview`.
  - Fix `CompleteRequestForm.jsx` blank-overwrite bug and `rental_type` default value.
- **Verify:** Backend pytest, frontend vitest, build.

### Phase 2: Machinery & Operator Management
- **Backend:**
  - Extend `machines` schema/service/router: unique `code`, model, manufacturer, registration number, purchase date/cost, current meter/engine hours, condition, `availability_status` (`available`/`booked`/`working`/`maintenance`/`breakdown`/`inactive`), assigned operator, service interval hours, last/next service due, aggregated fuel/maintenance/utilization/booking history, deactivate, machine photos/documents upload/download.
  - Extend `operators` schema/service/router: contact phone, address, employment details, join date, wage structure (`daily`/`monthly`, rate), assigned machine, linked `user_id`, `GET /operators/{id}`, `GET /operators/{id}/shifts`, attendance records, advances, work history, performance summary.
  - Add `GET /operator/me/dashboard` (operator-scoped).
- **Frontend:**
  - `MachineryScreen` + `MachineDetailScreen` (CRUD, status, specs, meter, assigned operator, history, costs, docs/photos).
  - `OperatorsScreen` + `OperatorDetailScreen` (CRUD, shifts editor, leave, attendance, assigned machine, history, performance).
  - `OperatorDashboard` (mobile-first shell for operator role).
- **Verify:** Create machine & operator E2E tests, overlap checks, access restrictions.

### Phase 3: Booking, Scheduling & Job Management
- **Backend:**
  - Replace hardcoded `STANDARD_RATES` in `reservation_checks.py` with DB-backed `settings` rates; add `estimated_price_paise` and booking cancellation.
  - Split `jobs/service.py` into clean focused submodules (`service.py`, `lifecycle.py`, `media.py`).
  - Expand job lifecycle: `pending → assigned → accepted → in_progress → completed → farmer_confirmed → billed` (plus `disputed`, backward-compatible status mapping for existing tests).
  - Enforce operator ownership on operator-scoped job routes.
  - Add job delay reporting, breakdown reporting link, dispute handling, OTP/one-time confirmation token link for farmers (without requiring full farmer login).
  - Add configurable rainfall threshold read from `settings`.
  - Expose `reschedule_history` in reservation response.
- **Frontend:**
  - Upgrade `BookingsScreen` (searchable farmer/field pickers, price estimate, group booking toggle, pagination) + dedicated `GroupBookingsScreen`.
  - Upgrade `SchedulingScreen` (dropdown pickers in `ReservationPanel` & `RescheduleForm`, full window/reservation details in `CalendarPanel`, week view, admin `TravelPanel` CRUD, queue override picker).
  - Upgrade `JobsScreen` (auto-reload on filter change, reservation dropdown in `CreateJobForm`, photo preview, delay/dispute/confirmation-link actions).
  - Operator mobile screens: `My Jobs`, `Job History`, full job execution controls.
- **Verify:** Double-booking prevention, travel buffer, operator ownership, full job lifecycle tests.

### Phase 4: Billing, Invoices & Payments
- **Backend:**
  - Extend `billing` with sequential invoice numbering (`DAR-YYYY-####`), draft→issued→partially_paid→paid→cancelled states, configurable rate calculation (hour/acre/day/job), additional charges, discounts, group booking discounts, deposits, configurable tax %, PDF invoice generation, and printable receipt HTML/PDF.
  - Add `payments` module (record cash/UPI/bank/online-verified payments, idempotency, atomic invoice balance recalculation, payment receipts, outstanding dues list, farmer payment reminders into notification outbox).
- **Frontend:**
  - Upgrade `BillingScreen` (draft invoice editing, charges/discounts/tax/deposit, issue invoice, PDF download, status filters, outstanding balance).
  - Add `PaymentsScreen` (record payment, partial payments, receipt view, payment history, send reminder).
- **Verify:** Partial payment balance math, zero double-counting, PDF export, idempotency tests.

### Phase 5: Subsidies, Expenses, Payroll & Loans
- **Backend:**
  - `subsidies` module: configurable schemes (category, dept, eligibility, percentage or fixed amount, max limit), applications (`draft → submitted → under_review → approved/rejected → amount_received`), separate tracking of approved vs received vs pending amounts (never mixed with rental revenue), document attachments.
  - `expenses` module: CRUD by category, machine link, vendor, receipt note, date filters.
  - `payroll` module: operator attendance, daily/monthly wage calculations, advances, deductions, wage payouts, outstanding wages.
  - `loans` module: loan records (lender, principal, rate, tenure, machine link), auto-generated EMI schedule, mark EMI paid.
- **Frontend:**
  - `SubsidiesScreen`, `ExpensesScreen`, `PayrollScreen`, `LoansScreen`.
- **Verify:** Subsidy separation from revenue, configurable % calculation (e.g., 40%), EMI math, payroll balance tests.

### Phase 6: Small Tools, Fuel, Maintenance & Incidents
- **Backend:**
  - `tools` module: battery sprayers, water pumps, configurable tools, stock/available/rented counts, atomic checkout/return, overdue fee calc, damage photos & assessment, deposit deductions/refunds, inventory movement history.
  - Upgrade `fuel` module: operator association, receipt upload, fuel consumption reports per machine/period.
  - `maintenance` module: scheduled service reminders based on engine-hour intervals, work orders, mechanic assignment, spare parts, costs (auto-updates machine `next_service_due` and `maintenance_cost`).
  - `incidents` module: breakdown/stuck-machine reports, downtime tracking, quarantine machine status, replacement machine assignment, affected booking rescheduling + farmer notification.
- **Frontend:**
  - `ToolsInventoryScreen`, `FuelScreen`, `MaintenanceScreen`, upgraded `IncidentScreen` (replacing placeholder).
  - Operator mobile screens: `Fuel Records`, `Breakdown Reports`, `Maintenance Alerts`, `Attendance & Wages`.
- **Verify:** Stock oversell prevention, deposit settlement math, breakdown quarantine & reschedule, fuel report totals.

### Phase 7: Owner Dashboard, Reports & Analytics
- **Backend:**
  - `analytics` module (real MongoDB aggregations — zero fake data):
    - Admin overview KPIs
    - Owner summary: revenue, expenses, net profit, receivables, subsidies (applied/approved/received separately), payroll, loans/EMI
    - Machine-wise profitability & utilization
    - Village-wise outstanding dues & collections
    - Monthly/seasonal trends & downloadable CSV reports
- **Frontend:**
  - Dedicated read-only `Owner` layout & pages: Business Overview, Revenue, Expenses, Profit & Loss, Machinery Profitability, Utilization, Receivables, Village Dues, Payroll, Loans & EMI, Subsidies, Seasonal Reports.
  - Upgraded `Admin ReportsScreen` and `DashboardOverview`.
- **Verify:** Cross-check every report total against underlying invoices, payments, expenses, fuel, maintenance, payroll, and subsidies.

### Phase 8: End-to-End QA, Security Audit & Polish
- Run all 15 mandatory acceptance scenarios against backend tests, API integration checks, and live browser tests.
- Check responsive desktop & mobile layouts.
- Verify role authorization (unauthorized requests return 401/403 from backend).
- Run backend pytest, frontend vitest, production build, and `git diff` audit.
- Update `docs/FEATURE_STATUS.md` and `docs/API_INTEGRATION_MATRIX.md` with actual verified results.
