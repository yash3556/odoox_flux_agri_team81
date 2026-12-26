# API

## Status and conventions

The backend now implements the routes listed in the "Implemented backend
surface" section. The remaining table contains proposed endpoints that have not
yet been implemented.

Use JSON for ordinary requests and responses. Protect non-public routes with authentication and enforce role permissions in the backend. Use a consistent API prefix (proposed: `/api/v1`).

## Implemented backend surface

All routes use the `/api/v1` prefix and require admin/staff JWT authentication
unless noted otherwise.

| Module | Implemented endpoint surface |
| --- | --- |
| Auth | `POST /auth/login`, `GET /auth/me`, `POST /auth/otp/request`, `POST /auth/otp/verify` |
| Farmers/fields | `POST /farmers`, `GET /farmers/lookup`, `GET/PUT /district-conversions/{district}`, `POST/GET /farmers/{farmer_id}/fields` |
| Booking intake | `POST /booking-requests`, `GET /booking-requests`, `PATCH /booking-requests/{request_id}` |
| Documents | `POST /documents/farmers/{farmer_id}`, `GET /documents`, `PATCH /documents/{document_id}/review`, `GET /documents/{document_id}/content` |
| Machines/operators | `POST/GET /machines`, `PATCH /machines/{machine_id}`, `POST/GET /operators`, `PATCH /operators/{operator_id}`, `PUT /operators/{operator_id}/shifts`, `POST/GET /operators/{operator_id}/leave` |
| Scheduling | `GET /scheduling/queue`, `POST /scheduling/queue/{request_id}/override`, `POST /scheduling/reservations`, `GET /scheduling/reservations`, `GET /scheduling/calendar/day`, `GET /scheduling/calendar/week`, `PUT/GET /scheduling/rainfall`, `POST /scheduling/reservations/{reservation_id}/reschedule`, `GET/PUT /village-travel-times/{from}/{to}` |
| Jobs | `POST /jobs`, `GET /jobs`, `GET /jobs/operator/{operator_id}`, `GET /jobs/{job_id}`, `PATCH /jobs/{job_id}/start`, `PATCH /jobs/{job_id}/readings`, `POST/GET /jobs/{job_id}/completion-photo`, `PATCH /jobs/{job_id}/farmer-confirmation`, `POST /jobs/{job_id}/complete` |
| Billing | `GET /billing/bills`, `GET /billing/bills/{bill_id}` |
| Fuel | `POST /fuel/refills`, `GET /fuel/refills` |

## Proposed endpoints not implemented yet

| Module | Proposed endpoint surface |
| --- | --- |
| Auth | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| Farmers | `GET /farmers`, `POST /farmers`, `GET /farmers/{farmer_id}`, `PATCH /farmers/{farmer_id}` |
| Fields | `GET /farmers/{farmer_id}/fields`, `POST /farmers/{farmer_id}/fields`, `GET /fields/{field_id}`, `PATCH /fields/{field_id}` |
| Bookings | `GET /bookings`, `POST /bookings`, `GET /bookings/{booking_id}`, `PATCH /bookings/{booking_id}`, `POST /bookings/{booking_id}/cancel`, `POST /booking-groups` |
| Scheduling | `GET /availability`, `GET /schedule`, `POST /assignments`, `PATCH /assignments/{assignment_id}` |
| Machines | `GET /machines`, `POST /machines`, `GET /machines/{machine_id}`, `PATCH /machines/{machine_id}` |
| Operators | `GET /operators`, `POST /operators`, `GET /operators/{operator_id}`, `GET /operators/{operator_id}/shifts`, `POST /operators/{operator_id}/shifts` |
| Jobs | `GET /jobs`, `GET /jobs/{job_id}`, `POST /jobs/{job_id}/readings`, `POST /jobs/{job_id}/photos`, `POST /jobs/{job_id}/complete` |
| Billing | `GET /invoices`, `GET /invoices/{invoice_id}`, `POST /bookings/{booking_id}/invoice`, `POST /billing/estimates` |
| Accounts | `GET /farmers/{farmer_id}/account`, `GET /payments`, `POST /payments` |
| Tools | `GET /tools`, `POST /tool-checkouts`, `POST /tool-checkouts/{checkout_id}/return` |
| Fuel | `GET /fuel-records`, `POST /fuel-records` |
| Maintenance | `GET /maintenance-records`, `POST /maintenance-records`, `PATCH /maintenance-records/{record_id}`, `POST /machines/{machine_id}/breakdowns` |
| Inventory | `GET /inventory/items`, `POST /inventory/items`, `POST /inventory/transactions`, `GET /inventory/reorder-alerts` |
| Notifications | `GET /notifications`, `POST /notifications`, `POST /notifications/{notification_id}/retry` |
| Analytics | `GET /analytics/operations`, `GET /analytics/revenue`, `GET /analytics/machine-utilization` |
| Subsidies | `GET /subsidies`, `POST /subsidies`, `GET /subsidies/{record_id}`, `PATCH /subsidies/{record_id}` |

## Contract requirements

- Specify allowed roles and ownership checks for every route.
- Use request validation for identifiers, units, dates, numeric values, and state transitions.
- Define pagination and filtering for list endpoints.
- Return explicit errors for invalid state transitions, conflicts, and authorization failures.
- Define upload limits, allowed media types, and access rules for photo endpoints.
- Document idempotency behavior for payment and booking-creation requests where retries could duplicate effects.

Endpoint names and verbs are a starting proposal and may change during API design.
