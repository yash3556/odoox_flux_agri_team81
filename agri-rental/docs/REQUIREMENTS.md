# Requirements

## Problem statement

Agricultural equipment rentals involve coordinating farmers, fields, machines, operators, schedules, completed work, charges, and payments. Agri Rental is intended to provide one system for recording and coordinating those activities, including operational support such as maintenance, fuel, tools, spare parts, notifications, and reporting.

This is a product outline, not a finalized acceptance specification. Workflow details and local operating policies still need confirmation.

## Roles

The planned roles are:

| Role | Intended responsibility |
| --- | --- |
| Admin | Configure the service, manage users and reference data, oversee operations and reports |
| Operator | See assigned work and shifts, record job progress and readings, confirm completed work |
| Mechanic | See maintenance work, record breakdowns, inspections, and repairs |
| Farmer | Maintain their own profile and fields, request equipment, follow bookings, review charges and dues |

Authorization must be enforced by the backend, not only by frontend routes. Exact permissions for each action remain to be specified in the permissions matrix.

## Planned module features

- **Authentication and permissions:** sign-in, session/token handling, role-based access.
- **Farmers:** farmer records and contact details.
- **Fields:** field boundaries or descriptions, area, unit conversion, and crop details.
- **Bookings:** booking requests, group bookings, and a request queue.
- **Scheduling:** machine availability, travel-time considerations, and work allocation.
- **Machines:** machine records and operational status.
- **Operators:** operator records, shifts, assignments, working hours, and pay records.
- **Jobs:** work progress, meter readings, photos, and completion confirmation.
- **Billing:** charges based on hours, area, and/or days, according to configured policy.
- **Accounts:** payments, account credit, balances, and dues.
- **Tools:** tool checkout and return, deposits, and damage records.
- **Fuel:** fuel usage and related records.
- **Maintenance:** service due tracking, breakdowns, and repairs.
- **Inventory:** spare parts and reorder alerts.
- **Notifications:** operational messages, including Hindi templates.
- **Analytics:** operational and financial summaries.
- **Subsidies:** records supporting subsidy-related workflows.

## Quality and operational requirements

- Prevent conflicting allocations for the same machine and time.
- Keep an auditable record of booking, job, billing, and payment changes.
- Protect personal and financial data with authenticated, role-appropriate access.
- Store uploaded job and damage photos with appropriate access controls.
- Make units and policy-dependent calculations explicit and configurable.
- Provide understandable validation errors and preserve the history needed to investigate disputes.

## Decisions needed

Before production behavior is implemented, confirm the permissions matrix, supported regions and bigha conversion factors, booking priority rules, billing rate/tax policy, late-fee policy, payment workflow, photo retention, and subsidy requirements.
