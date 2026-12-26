# Database

## Status

MongoDB is the planned datastore. The collections and fields below are an initial modeling proposal, not a finalized schema or deployed indexes. Field names and validation rules should be agreed before migrations or production data are introduced.

## Proposed collections

| Collection | Candidate fields |
| --- | --- |
| `users` | `_id`, `name`, `phone`, `password_hash`, `role`, `active`, `created_at`, `updated_at` |
| `farmers` | `_id`, `user_id`, `village_id`, `name`, `phone`, `created_at`, `updated_at` |
| `villages` | `_id`, `name`, `region`, `created_at` |
| `fields` | `_id`, `farmer_id`, `name`, `area_value`, `area_unit`, `area_acres`, `crop`, optional location data |
| `machines` | `_id`, `name`, `type`, `status`, `rate_plan_id`, `meter_type`, `created_at`, `updated_at` |
| `operators` | `_id`, `user_id`, `active`, employment/pay details |
| `bookings` | `_id`, `farmer_id`, `field_id`, `machine_type`, `requested_at`, requested time window, `status`, optional group reference |
| `assignments` | `_id`, `booking_id`, `machine_id`, `operator_id`, scheduled interval, `status` |
| `jobs` | `_id`, `booking_id`, start/end readings and timestamps, work measurements, photo references, confirmation status |
| `invoices` | `_id`, `booking_id`, charge lines, totals, currency, status, timestamps |
| `payments` | `_id`, `farmer_id`, optional invoice reference, amount, method, status, received timestamp |
| `tools` / `tool_checkouts` | tool identity and condition; checkout, return, deposit, and damage records |
| `fuel_records` | `_id`, `machine_id`, optional job reference, quantity, unit, cost, timestamp |
| `maintenance_records` | `_id`, `machine_id`, type, due/occurred dates, status, work and parts references |
| `inventory_items` / `inventory_transactions` | part identity, stock quantity, reorder threshold, and stock movements |
| `notifications` | `_id`, recipient, template/language, delivery status, timestamps |
| `subsidy_records` | `_id`, farmer reference, program reference, amount/status, supporting references |

Whether some of these are embedded documents or separate collections depends on access patterns and audit requirements.

## Common data conventions to decide

- Use MongoDB `ObjectId` references consistently; define serialization at the API boundary.
- Store timestamps in UTC and convert for display using the confirmed service timezone.
- Store money as integer minor units with an explicit currency, or choose another precise representation; do not use binary floating-point for monetary totals.
- Preserve source measurements and units when storing normalized values such as acres.
- Define soft-delete, retention, and audit-history requirements before implementing destructive updates.

## Candidate indexes

These are logical index requirements; exact index definitions must follow confirmed uniqueness and query behavior.

- Unique normalized user phone number, if phone is the chosen unique login identifier.
- `farmers`: `user_id`; query fields such as `village_id` and normalized phone as needed.
- `fields`: `farmer_id`.
- `bookings`: `(status, requested_at)` for queue views; `(farmer_id, requested_at)` for farmer history.
- `assignments`: `(machine_id, scheduled_start, scheduled_end)` and `(operator_id, scheduled_start)`.
- `jobs`: unique `booking_id` if the business rule is one job per booking; otherwise a non-unique lookup index.
- `invoices` and `payments`: farmer and status/date lookup indexes.
- Machine maintenance and inventory: machine/status/due date and item/reorder-state query indexes.

MongoDB indexes alone do not automatically prevent overlapping time intervals. Booking allocation needs an atomic concurrency strategy and tests for simultaneous requests. If deployment uses a replica set, transactions may be an option; the final strategy depends on deployment topology.
