# Agri Rental

Agri Rental is an equipment-rental platform for agricultural communities. The
backend currently implements farmer intake, fields, staff authentication,
documents, machines/operators, scheduling, rainfall-aware reservations,
operator jobs, automatic billing, and diesel refill tracking.

## Planned stack

- Backend: Python with FastAPI
- Database: MongoDB
- Frontend: React with JavaScript
- Local database: Docker Compose

## Prerequisites

Once implementation begins, development is expected to require:

- Python and `pip`
- Node.js and npm
- Docker Desktop or Docker Engine

Exact supported versions will be documented after they are selected and tested.

## Setup and run

The backend workflow is runnable from `backend`. The frontend provides the
public landing page, admin/staff login, protected application layout, and
Scenario 1–3 screens that are backed by existing APIs.

1. Start the local MongoDB service from the project root:

   ```powershell
   docker run --name dharti-mongodb --restart unless-stopped `
     -p 27017:27017 -v dharti-mongodb-data:/data/db -d mongo:8.0
   ```

2. Configure the backend environment by copying `backend\.env.example` to `backend\.env`, then fill in the local settings.

3. Install backend dependencies and start the API:

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m uvicorn app.main:app --reload
   ```

4. Configure and start the frontend:

   ```powershell
   cd frontend
   Copy-Item .env.example .env
   npm ci
   npm run dev
   ```

5. Run frontend tests and a production build:

   ```powershell
   cd frontend
   npm test
   npm run build
   ```

6. Run backend tests from `backend`:

   ```powershell
   python -m pytest
   ```

## Project documentation

- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Database](docs/DATABASE.md)
- [API](docs/API.md)
- [Business rules](docs/RULES.md)
- [Build tasks](docs/TASKS.md)
- [Frontend endpoint mapping](docs/FRONTEND_ENDPOINT_MAPPING.md)
- [Contributing](CONTRIBUTING.md)

## Project status

The backend is implemented beyond the original scaffold. The frontend now
integrates existing admin/staff authentication, farmer intake, booking,
scheduling, rainfall, jobs, fuel and billing APIs. Operator login, OTP
confirmation, incident workflows, payments, tools, maintenance, inventory,
analytics and subsidy workflows remain unavailable until their backend APIs
exist.