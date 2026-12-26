# Build tasks

This is the proposed implementation order. Status reflects the scaffold as of this document: no application behavior has been implemented.

Status legend: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `DONE`.

| Order | Task | Dependencies | Status |
| --- | --- | --- | --- |
| 1 | Confirm product policies: roles/permissions, regional units, queue priority, billing, late fees, timezone, and payment workflow | None | NOT STARTED |
| 2 | Select supported runtime versions and finalize local development configuration | None | NOT STARTED |
| 3 | Implement backend configuration, MongoDB lifecycle, health check, and index management | 2 | NOT STARTED |
| 4 | Implement authentication, user records, and backend permission enforcement | 1, 3 | NOT STARTED |
| 5 | Implement farmers, villages, fields, unit configuration, and validation | 1, 3, 4 | NOT STARTED |
| 6 | Implement machines, operators, shifts, and availability data | 1, 3, 4 | NOT STARTED |
| 7 | Implement booking requests, group bookings, queue behavior, and concurrency-safe allocation | 1, 5, 6 | NOT STARTED |
| 8 | Implement jobs, readings, photos, and completion workflow | 7 | NOT STARTED |
| 9 | Implement billing, invoices, accounts, payments, and dues | 1, 8 | NOT STARTED |
| 10 | Implement tools, fuel, maintenance, and inventory workflows | 3, 6, 7 | NOT STARTED |
| 11 | Implement notifications and Hindi templates | 4, 7, 8 | NOT STARTED |
| 12 | Implement React foundation, role-based navigation, API clients, and shared UI | 2, 4 | NOT STARTED |
| 13 | Build frontend features against the documented API contracts | 5-11, 12 | NOT STARTED |
| 14 | Implement analytics and subsidy workflows | 5-11 | NOT STARTED |
| 15 | Add end-to-end coverage, deployment configuration, operational docs, and release checks | 3-14 | NOT STARTED |

Update task status and dependencies as implementation progresses. A task should be marked `BLOCKED` only with the unresolved decision or prerequisite recorded in its issue or task notes.
