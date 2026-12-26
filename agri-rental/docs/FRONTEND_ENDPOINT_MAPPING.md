# Frontend Endpoint Mapping

This document records the backend surface inspected for the frontend
implementation. It is intentionally limited to endpoints that exist in the
current FastAPI application.

All routes use the `/api/v1` prefix. Protected routes require a Bearer token
created by `POST /auth/login`.

## Authentication

| UI feature | Endpoint | Request | Response | Implemented | Frontend possible |
| --- | --- | --- | --- | --- | --- |
| Admin/staff login | `POST /auth/login` | `{phone, password}` | `{access_token, token_type, user:{id,name,role}}` | Yes | Yes |
| Current user | `GET /auth/me` | Bearer token | `{id,name,phone,role}` | Yes | Yes |
| Operator login | Not present | — | — | No | No |

The backend only accepts `admin` and `staff` roles. The frontend must not
invent an operator login or expose operator-ID selection as authentication.

## Scenario 1: Farmer and booking intake

| UI feature | Endpoint | Request | Response | Implemented | Frontend possible |
| --- | --- | --- | --- | --- | --- |
| Register farmer | `POST /farmers` | `{name,mobile,village,district}` | Farmer response | Yes | Yes |
| Returning farmer lookup | `GET /farmers/lookup?mobile=...` | Query mobile | Farmer, fields and past requests | Yes | Yes |
| Read district conversion | `GET /district-conversions/{district}` | Path district | Conversion and source note | Yes | Yes |
| Set district conversion | `PUT /district-conversions/{district}` | `{bigha_acres,source_note}` | Conversion response | Yes | Yes |
| Register field | `POST /farmers/{farmer_id}/fields` | `{name,area_value,area_unit,crop}` | Field response | Yes | Yes |
| List farmer fields | `GET /farmers/{farmer_id}/fields` | Path farmer ID | Field list | Yes | Yes |
| Create booking request | `POST /booking-requests` | Booking request create schema | Booking request response | Yes | Yes |
| List booking requests | `GET /booking-requests` | Optional farmer/group filters and pagination | Booking request list | Yes | Yes |
| Complete booking request | `PATCH /booking-requests/{request_id}` | Booking request update schema | Booking request response | Yes | Yes |
| Notification previews | `GET /notifications/outbox` | Optional delivery status and pagination | Notification preview list | Yes | Yes |

`BookingRequestCreate` supports:

- `source`: `call`, `whatsapp_voice_note`, `missed_call`, `walk_in`,
  `sarpanch_group`
- `farmer_id`, `field_id`, `group_booking_id`
- contact name/mobile, village/district
- `rental_type`, `requested_date`, reported area/unit, crop
- group name/size and agreed rate
- notes

The response contains `status`:

- `needs_information`
- `received`
- `reviewed`

The frontend must label `needs_information` requests as incomplete.

Notification previews are only stored Hindi/WhatsApp click-to-chat previews.
The UI must not claim that a message was delivered.

## Scenario 2: Scheduling and rainfall

| UI feature | Endpoint | Request | Response | Implemented | Frontend possible |
| --- | --- | --- | --- | --- | --- |
| FCFS queue | `GET /scheduling/queue?requested_date=YYYY-MM-DD` | Optional requested date | Queue entries | Yes | Yes |
| Admin queue override | `POST /scheduling/queue/{request_id}/override` | `{reason}` | Override response | Yes | Admin only |
| Create reservation | `POST /scheduling/reservations` | `{booking_request_id,machine_ids,operator_id,starts_at,ends_at}` | Reservation response | Yes | Yes |
| Day reservations | `GET /scheduling/reservations?day=YYYY-MM-DD` | Day query | Reservation list | Yes | Yes |
| Day calendar | `GET /scheduling/calendar/day?day=YYYY-MM-DD` | Day query | Machines/operators and free windows | Yes | Yes |
| Week calendar | `GET /scheduling/calendar/week?week_of=YYYY-MM-DD` | Week query | Seven day calendars | Yes | Yes |
| Record rainfall | `PUT /scheduling/rainfall/{village}/{day}` | `{rainfall_mm,source_note}` | Rainfall response | Yes | Yes |
| List rainfall | `GET /scheduling/rainfall` | `start_day,end_day,village` | Rainfall records | Yes | Yes |
| Manual reschedule | `POST /scheduling/reservations/{reservation_id}/reschedule` | Reservation fields plus `reason` | Reservation response | Yes | Yes |
| List travel times | `GET /village-travel-times` | None | Travel-time list | Yes | Yes |
| Read travel time | `GET /village-travel-times/{from}/{to}` | Path villages | Travel-time response | Yes | Yes |
| Set travel time | `PUT /village-travel-times/{from}/{to}` | `{travel_minutes}` | Travel-time response | Yes | Admin only |

The backend currently uses a fixed 100 mm threshold. The frontend must label
rainfall records as manually entered and must not claim automatic weather
forecasting or scheduling.

The backend exposes operator shift and leave APIs under `/operators`, but the
frontend may display them only when the relevant operator IDs are available.

## Scenario 3: Operator jobs and fuel

| UI feature | Endpoint | Request | Response | Implemented | Frontend possible |
| --- | --- | --- | --- | --- | --- |
| Create job | `POST /jobs` | `{reservation_id}` | Job response | Yes | Staff/admin |
| List jobs | `GET /jobs` | Optional status | Job list | Yes | Staff/admin |
| Operator job list | `GET /jobs/operator/{operator_id}` | Operator ID and optional day | Job list | Yes | Backend does not enforce operator ownership |
| Read job | `GET /jobs/{job_id}` | Path job ID | Job response | Yes | Yes |
| Start job | `PATCH /jobs/{job_id}/start` | `{start_hour_meter}` | Job response | Yes | Yes |
| Record readings | `PATCH /jobs/{job_id}/readings` | `{end_hour_meter,actual_area_acres}` | Job response | Yes | Yes |
| Upload completion photo | `POST /jobs/{job_id}/completion-photo` | Multipart `file` | Job response | Yes | Yes |
| Read completion photo | `GET /jobs/{job_id}/completion-photo` | Path job ID | File response | Yes | Yes |
| Farmer confirmation | `PATCH /jobs/{job_id}/farmer-confirmation` | `{confirmed,confirmed_by,remarks}` | Job response | Yes | UI only; not OTP verified |
| Complete job | `POST /jobs/{job_id}/complete` | None | Job response | Yes | Yes |
| Create refill | `POST /fuel/refills` | `{machine_id,job_id,liters,cost_paise,hour_meter,refilled_at,source_note}` | Refill response | Yes | Yes |
| List refills | `GET /fuel/refills` | Optional machine/job filters | Refill list | Yes | Yes |
| Read bills | `GET /billing/bills` | Optional farmer ID | Bill list | Yes | Yes |
| Read bill | `GET /billing/bills/{bill_id}` | Path bill ID | Bill response | Yes | Yes |

The current farmer confirmation endpoint trusts a manually entered name and
checkbox. The frontend must label this as an existing non-OTP confirmation
workflow, not reliable farmer verification.

The current job endpoints use `admin` or `staff` authorization. There is no
dedicated operator role or operator ownership check. The frontend must not
use an operator ID as a security mechanism.

## Machines and operators

| UI feature | Endpoint | Request | Response | Implemented | Frontend possible |
| --- | --- | --- | --- | --- | --- |
| Create machine | `POST /machines` | `{code,name,machine_type}` | Machine response | Yes | Admin/staff |
| List machines | `GET /machines` | Optional type/active filters | Machine list | Yes | Yes |
| Update machine | `PATCH /machines/{machine_id}` | `{name,is_active}` | Machine response | Yes | Yes |
| Create operator | `POST /operators` | `{employee_code,name}` | Operator response | Yes | Admin/staff |
| List operators | `GET /operators` | Optional active filter | Operator list | Yes | Yes |
| Update operator | `PATCH /operators/{operator_id}` | `{name,is_active}` | Operator response | Yes | Yes |
| Set shifts | `PUT /operators/{operator_id}/shifts` | `{shifts:[...]}` | Shift response | Yes | Admin/staff |
| Add leave | `POST /operators/{operator_id}/leave` | `{starts_at,ends_at,reason}` | Leave response | Yes | Admin/staff |
| List leave | `GET /operators/{operator_id}/leave` | Path operator ID | Leave list | Yes | Admin/staff |

## Blocked frontend features

The following features cannot be implemented against the current backend:

- Dedicated operator login
- Operator-to-job ownership enforcement
- OTP-based farmer confirmation
- Confirmation history/retry
- Machine-stuck incident report and recovery
- Incident photos, expenses and downtime
- Machine quarantine until inspection
- Automatic weather-provider forecast
- Configurable rainfall threshold
- Field soil type and accessibility
- Tool checkout, return, damage and deposit workflow
- Maintenance, inventory and breakdown workflow
- Payment recording and outstanding dues
- Operator payroll
- Subsidy tracking
- Analytics and profitability dashboards

These features must be shown as unavailable or "coming soon", not simulated.
