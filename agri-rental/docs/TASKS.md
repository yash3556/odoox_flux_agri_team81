# Build tasks

This is the implementation order. Status reflects the current backend implementation;
frontend and several later-domain workflows remain incomplete.

Status legend: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `DONE`.

| Order | Task | Dependencies | Status |
| --- | --- | --- | --- |
| 1 | Confirm product policies: roles/permissions, regional units, queue priority, billing, late fees, timezone, and payment workflow | None | NOT STARTED |
| 2 | Select supported runtime versions and finalize local development configuration | None | NOT STARTED |
| 3 | Implement backend configuration, MongoDB lifecycle, health check, and index management | 2 | DONE |
| 4 | Implement authentication, user records, and backend permission enforcement | 1, 3 | DONE |
| 5 | Implement farmers, villages, fields, unit configuration, and validation | 1, 3, 4 | DONE |
| 6 | Implement machines, operators, shifts, and availability data | 1, 3, 4 | DONE |
| 7 | Implement booking requests, group bookings, queue behavior, and concurrency-safe allocation | 1, 5, 6 | DONE |
| 8 | Implement jobs, readings, photos, and completion workflow | 7 | DONE |
| 9 | Implement billing, invoices, accounts, payments, and dues | 1, 8 | IN PROGRESS |
| 10 | Implement tools, fuel, maintenance, and inventory workflows | 3, 6, 7 | IN PROGRESS |
| 11 | Implement notifications and Hindi templates | 4, 7, 8 | DONE |
| 12 | Implement React foundation, role-based navigation, API clients, and shared UI | 2, 4 | IN PROGRESS |
| 13 | Build frontend features against the documented API contracts | 5-11, 12 | IN PROGRESS |
| 14 | Implement analytics and subsidy workflows | 5-11 | NOT STARTED |
| 15 | Add end-to-end coverage, deployment configuration, operational docs, and release checks | 3-14 | NOT STARTED |

Update task status and dependencies as implementation progresses. A task should be marked `BLOCKED` only with the unresolved decision or prerequisite recorded in its issue or task notes.
