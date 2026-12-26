# Agri Rental

Agri Rental is a planned equipment-rental platform for agricultural communities. It is intended to help staff manage farmers, fields, machinery, bookings, work assignments, billing, payments, tools, fuel, maintenance, inventory, and reporting.

The project is currently a scaffold. The application code, dependency manifests, database setup, and runnable commands have not been implemented yet.

## Planned stack

- Backend: Python with FastAPI
- Database: MongoDB
- Frontend: React with JavaScript
- Local database: Docker Compose

## Prerequisites

Once implementation begins, development is expected to require:

- Python and `pip`
- Node.js and npm
- Docker Desktop with Docker Compose

Exact supported versions will be documented after they are selected and tested.

## Setup and run

The following is the intended workflow; these commands will become runnable after the corresponding scaffold files are populated.

1. Start the local MongoDB service from the project root:

   ```powershell
   docker compose up -d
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

4. Configure the frontend environment by copying `frontend\.env.example` to `frontend\.env`, then install dependencies and start the development server:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

5. Run backend tests from `backend` after tests and dependencies have been implemented:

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
- [Contributing](CONTRIBUTING.md)

## Project status

Design notes in `docs/` describe intended behavior and proposed interfaces, not an already working system. Decisions marked as open must be confirmed before implementation relies on them.