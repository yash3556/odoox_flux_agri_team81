# Dharti Agri Rentals backend

This backend implements the **Calls before the monsoon** intake workflow and
the initial **After the 100 mm rain** resource setup: staff authentication,
farmer registration and recognition, fields with district-configured bigha
conversion, incomplete/group booking requests, Hindi notification previews,
phone OTP verification, private farmer documents, machine/operator records,
operator shifts and leave, and directed village travel-time configuration.
Day-based reservations and the FCFS queue are implemented. Availability
calendars, rainfall tracking, work logs, tool checkout, maintenance, billing,
and payments are not implemented yet.

## Run locally

Requirements: Python 3.10+ and a reachable MongoDB instance. MongoDB is not
bundled with the backend. For a local MongoDB installation managed with Docker:

```powershell
docker run --name dharti-mongodb --restart unless-stopped `
  -p 27017:27017 -v dharti-mongodb-data:/data/db -d mongo:8.0
```

From the repository root, prepare the backend environment:

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
python -m pip install -r requirements.txt
```

Edit `.env` before startup:

- Set `JWT_SECRET` and `OTP_PEPPER` to different, independently generated
  random secrets (at least 32 characters each in production).
- Set `BOOTSTRAP_ADMIN_PHONE` and `BOOTSTRAP_ADMIN_PASSWORD` to create the
  initial admin. Optionally set the staff pair as well. Numbers can include
  `+91`, a leading `0`, spaces, or hyphens.
- Set `MONGODB_URI` and `MONGODB_DATABASE` for the target database.

Start the API:

```powershell
python -m uvicorn app.main:app --reload
```

Startup pings MongoDB, creates the declared indexes, and inserts configured
bootstrap accounts only when their normalized phone numbers are not already
present. Existing accounts are not reset. The interactive API reference is at
`http://127.0.0.1:8000/docs`; `GET /health` reports process health after startup.

Run backend tests from `backend`:

```powershell
python -m pytest -q
```

Most tests use isolated fake collections; they do not require a live MongoDB.

## API outline

All data routes are under `/api/v1`.

| Route | Access | Purpose |
| --- | --- | --- |
| `POST /auth/login`, `GET /auth/me` | Login / staff token | Admin and staff JWT login |
| `POST /auth/otp/request`, `POST /auth/otp/verify` | Public, rate-limited by mobile | Five-minute phone verification; OTP appears only in the backend console demo sender |
| `POST /farmers` | Admin/staff | Register one farmer per normalized mobile |
| `GET /farmers/lookup?mobile=...` | Admin/staff | Recognize the farmer and return profile, fields, and past requests |
| `GET/PUT /district-conversions/{district}` | Admin/staff | Read or set local acres-per-bigha conversion and its source note |
| `POST /farmers/{farmer_id}/fields`, `GET /farmers/{farmer_id}/fields` | Admin/staff | Save original area and canonical acres |
| `POST /booking-requests`, `GET /booking-requests`, `PATCH /booking-requests/{request_id}` | Admin/staff | Intake all request sources, retain incomplete requests, and add family requests to a sarpanch group |
| `GET /notifications/outbox` | Admin/staff | Review Hindi message previews and WhatsApp click-to-chat links |
| `POST /documents/farmers/{farmer_id}` | Admin/staff | Upload a land record or identity proof |
| `GET /documents`, `GET /documents/{document_id}/content` | Admin/staff | List and privately retrieve uploaded documents |
| `PATCH /documents/{document_id}/review` | Admin/staff | Approve or reject a pending document |
| `POST/GET /machines`, `PATCH /machines/{machine_id}` | Admin/staff | Register and maintain tractors and seed drills |
| `POST/GET /operators`, `PATCH /operators/{operator_id}` | Admin/staff | Register and maintain operators |
| `PUT /operators/{operator_id}/shifts` | Admin/staff | Replace the weekly local-time shift schedule |
| `POST/GET /operators/{operator_id}/leave` | Admin/staff | Record and list timezone-aware leave intervals |
| `GET /village-travel-times`, `GET /village-travel-times/{from}/{to}` | Admin/staff | Read configured directed travel times |
| `PUT /village-travel-times/{from}/{to}` | Admin only | Set a directed travel time in minutes |
| `GET /scheduling/queue?requested_date=YYYY-MM-DD` | Admin/staff | List ready requests in FCFS order |
| `POST /scheduling/queue/{request_id}/override` | Admin only | Move a ready request forward with a required, audited reason |
| `POST /scheduling/reservations` | Admin/staff | Reserve the required machine combination and operator as one logical allocation |
| `GET /scheduling/reservations?day=YYYY-MM-DD` | Admin/staff | List assigned jobs for a local calendar day |
| `POST /jobs` | Admin/staff | Create an operator job from a scheduled reservation |
| `GET /jobs`, `GET /jobs/operator/{operator_id}?day=YYYY-MM-DD` | Admin/staff | List all jobs or an operator's dashboard |
| `PATCH /jobs/{job_id}/start`, `PATCH /jobs/{job_id}/readings` | Admin/staff | Record the start hour meter, end hour meter, and actual area |
| `POST /jobs/{job_id}/completion-photo`, `GET /jobs/{job_id}/completion-photo` | Admin/staff | Upload and privately retrieve a JPG/PNG completion photo |
| `PATCH /jobs/{job_id}/farmer-confirmation`, `POST /jobs/{job_id}/complete` | Admin/staff | Record farmer confirmation and generate the bill |
| `GET /billing/bills`, `GET /billing/bills/{bill_id}` | Admin/staff | Read automatically generated bills |
| `POST /fuel/refills`, `GET /fuel/refills` | Admin/staff | Record and list diesel refills against machines and jobs |

Booking request statuses are intake-only (`needs_information`, `received`, or
`reviewed`). An intake message is never a machine allocation or booking
confirmation. `sarpanch_group` requests form a parent group record; family
requests link to its returned `group_booking_id`.

## Operational/security notes

- The notification outbox creates Hindi previews and `wa.me` links only. It
  displays request dates as `DD/MM/YYYY`, does not send WhatsApp messages, and
  does not mark them delivered.
- Demo OTPs are printed to the backend console. The API response and database
  contain no plaintext OTP. Limits are five minutes, five verification
  attempts, a 60-second resend cooldown, and five sends per rolling hour per
  mobile number.
- Uploaded files are limited to 5 MiB and accepted by JPG/PNG/PDF signatures,
  not by the client filename or declared MIME type. Files are stored under the
  configured private upload directory and are only served by an authenticated
  staff route.
- Job completion photos are limited to 5 MiB and accepted only by JPG/PNG
  signatures. A job requires start/end hour meters, actual area, a completion
  photo, and farmer confirmation before an automatic bill is generated.
- Billing uses the reservation's snapped rate. Hour-meter jobs are billed by
  elapsed hours; acre-based jobs are billed by actual recorded acres. The
  current implementation creates due bills but does not implement payments.
- Diesel refill records can be linked to both a machine and a job. A linked job
  must contain the selected machine.
- No full Aadhaar-number field exists. If Aadhaar is used as identity proof,
  upload a masked copy. Masking is a staff review responsibility; automatic
  OCR/redaction is not implemented.
- Bigha conversion is district-specific and must be entered with a verified
  local source note. No universal conversion is assumed.
- MongoDB stores timestamps as UTC. The client is configured with timezone-aware
  reads. The demo upload directory is local disk; production should use private
  object storage and a retention policy.
- Same-village travel is implicitly zero minutes and cannot be configured.
  Distinct village travel times are directed; an unknown direction must be
  configured before an allocation can rely on it. Weekly operator shifts use
  Asia/Kolkata wall-clock time; leave timestamps must include an explicit
  timezone and are stored in UTC.
- Reservation writes use a version compare-and-swap on one MongoDB schedule
  document. This prevents competing submissions from partially reserving a
  machine/operator set and does not require replica-set transactions. The
  single-document schedule is suitable for the current small fleet; archive or
  partition completed schedule history before approaching MongoDB's document
  size limit.
