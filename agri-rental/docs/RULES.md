# Business rules

## Status

This document records known requirements and policy decisions that still need an owner. No monetary rates, regional conversion factors, or late-fee values have been supplied; they must not be hardcoded as assumptions.

## Area and bigha conversion

- Preserve the farmer-entered area and its unit.
- Normalize area for calculations using `area_acres = area_value * acres_per_unit`.
- For acres, `acres_per_unit` is 1. For bigha, it must come from a confirmed region-specific configuration.
- Bigha does not have one universal conversion factor. Require a region or an explicit configured factor before converting; do not silently apply a global default.
- Record which factor/version was used so historical billing can be explained if regional settings change.
- Decide rounding precision and whether billing uses the source measurement or normalized area.

## Billing

The planned system supports hour-, acre-, and day-based charging. Define each rate in configuration or an auditable rate plan rather than embedding prices in code.

Candidate calculation model:

```text
subtotal = sum(charge_line.quantity * charge_line.unit_rate)
total = subtotal + approved adjustments + applicable tax
balance_due = total - successful payments - approved credits
```

Before implementation, define:

- Which billing basis applies to each machine/service, and whether multiple bases may be combined.
- Rate units, minimum charges, increments, rounding, taxes, discounts, subsidy offsets, and currency.
- The authoritative source for measured hours and area, including who can correct readings.
- When an invoice is generated and whether an issued invoice can be edited or only adjusted.

## Booking queue and allocation

The booking module requires a queue and scheduling must prevent double booking. A proposed baseline is first-in/first-out by server-recorded request time, with a stable identifier as a tie-breaker.

The baseline is not final until operators confirm whether priority, emergency requests, group bookings, village routing, machine suitability, or manual overrides change queue order. Record any override and its reason. Allocation must be concurrency-safe; a prior availability check is not sufficient by itself.

## Late fees and dues

No late-fee amount, grace period, or eligibility rule has been specified. Do not assess late fees until the responsible owner defines:

- Grace period and the event that starts the overdue clock.
- Fee type (fixed or percentage), rate, maximum, recurrence, and rounding.
- Exemptions, dispute holds, subsidy treatment, and reversal/waiver permissions.
- How fee changes apply to existing overdue balances.

Keep the original principal, fees, payments, credits, and adjustments distinguishable in account history.

## Jobs and completion

Job readings, photos, and confirmation should be timestamped and attributable to an authenticated user. Define the allowed correction and farmer-confirmation workflow before treating a job as billable.
