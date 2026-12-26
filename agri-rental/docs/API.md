# API

## Status and conventions

The routes below are a proposed REST surface for the planned FastAPI application. No endpoints are implemented yet; request/response schemas, pagination, error format, API versioning, and authentication transport must be finalized before clients depend on them.

Use JSON for ordinary requests and responses. Protect non-public routes with authentication and enforce role permissions in the backend. Use a consistent API prefix (proposed: `/api/v1`).

## Planned endpoints by module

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
