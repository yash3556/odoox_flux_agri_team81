# Architecture

## Status

The architecture below describes the intended design. The codebase is currently a scaffold and does not yet implement these components.

## Planned stack

| Layer | Planned technology |
| --- | --- |
| API | Python, FastAPI |
| Persistence | MongoDB |
| Web client | React with JavaScript |
| Local database service | Docker Compose |
| Authentication | JWT-based authentication, with implementation details to be finalized |

Exact runtime versions, deployment topology, and production hosting have not been selected.

## Folder layout

- `backend/app/core/`: configuration, database lifecycle/indexes, security, and permissions.
- `backend/app/modules/`: domain modules such as bookings, scheduling, billing, and maintenance.
- `backend/app/utils/`: shared unit and date helpers.
- `backend/scripts/`: development and seed-data scripts.
- `backend/tests/`: backend tests.
- `backend/uploads/`: planned local location for job and damage photos; production storage is undecided.
- `frontend/src/api/`: frontend API clients, organized by module.
- `frontend/src/routes/` and `frontend/src/layouts/`: route and role-specific application shells.
- `frontend/src/components/`: reusable UI, calendar, and map components.
- `frontend/src/features/`: user-facing domain features.
- `frontend/src/context/`, `hooks/`, and `utils/`: shared frontend state and helpers.

## Request flow

1. A user interacts with a page in the React client.
2. The page calls the relevant module API client, which sends an HTTP request to FastAPI.
3. FastAPI validates the request, authenticates the user, and applies backend permissions.
4. The relevant domain module applies business rules and coordinates persistence through the database layer.
5. The API returns a documented response or an explicit validation/authorization error.
6. The client presents the result and, where applicable, refreshes the relevant view.

File uploads and notifications may use separate services in a later deployment design; their transport and storage are not yet selected.

## Cross-cutting design constraints

- Keep domain rules in backend modules so they cannot be bypassed by a client.
- Treat booking allocation as a concurrency-sensitive operation; a simple availability read followed by an unprotected write is not sufficient to prevent double booking.
- Define database indexes alongside query and uniqueness requirements.
- Do not commit credentials; use environment configuration for local and deployed secrets.
- Record timestamps consistently and settle the service timezone policy before scheduling is implemented.
