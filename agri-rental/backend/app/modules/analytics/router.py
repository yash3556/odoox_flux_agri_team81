from collections import Counter
from typing import Annotated

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.billing.payments_service import get_receivables

router = APIRouter(prefix="/analytics", tags=["analytics"])
AdminRead = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "owner"))]
OwnerRead = Annotated[CurrentUser, Depends(require_roles("admin", "owner"))]

ISSUED_STATUSES = {"due", "partially_paid", "paid"}
OUTSTANDING_STATUSES = {"due", "partially_paid"}


def _count_map(items: list[dict], field: str, default: str = "unknown") -> list[dict]:
    counts = Counter(str(item.get(field) or default) for item in items)
    return [{"label": k.replace("_", " "), "key": k, "value": v} for k, v in counts.most_common()]


def _month_of(value) -> str:
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m")
    text = str(value or "")
    return text[:7] if len(text) >= 7 else "unknown"


def _build_monthly_trends(
    issued_bills: list[dict],
    completed_payments: list[dict],
    expenses: list[dict],
    fuel: list[dict],
    maint: list[dict],
    wages: list[dict],
) -> list[dict]:
    monthly: dict[str, dict] = {}

    def bucket(key: str) -> dict:
        return monthly.setdefault(
            key, {"month": key, "revenue_paise": 0, "collected_paise": 0, "expense_paise": 0}
        )

    for b in issued_bills:
        bucket(_month_of(b.get("issued_at") or b.get("created_at")))["revenue_paise"] += int(b.get("amount_paise", 0))
    for p in completed_payments:
        bucket(_month_of(p.get("payment_date") or p.get("paid_at")))["collected_paise"] += int(p.get("amount_paise", 0))
    for e in expenses:
        bucket(_month_of(e.get("expense_date") or e.get("created_at")))["expense_paise"] += int(e.get("amount_paise", 0))
    for f in fuel:
        bucket(_month_of(f.get("refilled_at") or f.get("created_at")))["expense_paise"] += int(f.get("cost_paise", 0))
    for m in maint:
        bucket(_month_of(m.get("service_date") or m.get("created_at")))["expense_paise"] += int(m.get("cost_paise", 0))
    for w in wages:
        bucket(_month_of(w.get("period") or w.get("created_at")))["expense_paise"] += int(w.get("earned_paise", 0))
    return sorted(monthly.values(), key=lambda x: x["month"])


@router.get("/admin-summary")
async def admin_summary(database: Annotated[AsyncDatabase, Depends(get_database)], _: AdminRead) -> dict:
    farmers = await database.farmers.count_documents({})
    villages = await database.villages.count_documents({"is_active": True})
    machines = await database.machines.find({}).to_list(length=500)
    avail_machines = sum(1 for m in machines if m.get("is_active", True) and m.get("availability_status", "available") == "available")
    booking_docs = await database.booking_requests.find({}).to_list(length=2000)
    incomplete_bookings = sum(1 for b in booking_docs if b.get("status") == "needs_information")
    jobs = await database.jobs.find({}).to_list(length=1000)
    pending_jobs = sum(1 for j in jobs if j.get("status") in {"scheduled", "pending", "assigned", "accepted", "in_progress", "awaiting_confirmation"})
    completed_jobs = sum(1 for j in jobs if j.get("status") in {"completed", "farmer_confirmed", "billed"})

    all_bills = await database.bills.find({}).to_list(length=2000)
    issued_bills = [b for b in all_bills if b.get("status") in ISSUED_STATUSES]
    open_bills = [b for b in all_bills if b.get("status") in OUTSTANDING_STATUSES]
    draft_bills = [b for b in all_bills if b.get("status") == "draft"]
    outstanding_paise = sum(max(0, int(b.get("amount_paise", 0)) - int(b.get("paid_paise", 0))) for b in open_bills)

    all_payments = await database.payments.find({}).to_list(length=2000)
    completed_payments = [p for p in all_payments if p.get("status", "completed") == "completed"]
    expenses = await database.expenses.find({}).to_list(length=2000)
    fuel = await database.fuel_refills.find({}).to_list(length=2000)
    maint = await database.maintenance_records.find({}).to_list(length=2000)
    wages = await database.operator_wages.find({}).to_list(length=2000)

    open_incidents = await database.incidents.count_documents({"status": {"$in": ["open", "in_recovery"]}})
    operators = await database.operators.count_documents({"is_active": True})
    village_counts = Counter((b.get("village") or "Unknown").strip() for b in booking_docs)
    total_expenses = (
        sum(int(e.get("amount_paise", 0)) for e in expenses)
        + sum(int(f.get("cost_paise", 0)) for f in fuel)
        + sum(int(m.get("cost_paise", 0)) for m in maint)
        + sum(int(w.get("earned_paise", 0)) for w in wages)
    )
    return {
        "total_farmers": farmers,
        "total_villages": villages,
        "total_machinery": len(machines),
        "available_machinery": avail_machines,
        "total_operators": operators,
        "active_bookings": len(booking_docs),
        "incomplete_bookings": incomplete_bookings,
        "pending_jobs": pending_jobs,
        "completed_jobs": completed_jobs,
        "draft_invoices": len(draft_bills),
        "outstanding_invoices": len(open_bills),
        "outstanding_amount_paise": outstanding_paise,
        "open_incidents": open_incidents,
        "billed_revenue_paise": sum(int(b.get("amount_paise", 0)) for b in issued_bills),
        "collected_cash_paise": sum(int(p.get("amount_paise", 0)) for p in completed_payments),
        "total_expenses_paise": total_expenses,
        "charts": {
            "machinery_by_status": _count_map(machines, "availability_status", "available"),
            "machinery_by_type": _count_map(machines, "machine_type"),
            "bookings_by_status": _count_map(booking_docs, "status"),
            "jobs_by_status": _count_map(jobs, "status"),
            "top_villages": [{"label": k, "key": k, "value": v} for k, v in village_counts.most_common(6)],
            "monthly_trends": _build_monthly_trends(issued_bills, completed_payments, expenses, fuel, maint, wages),
        },
    }


@router.get("/owner-overview")
async def owner_overview(database: Annotated[AsyncDatabase, Depends(get_database)], _: OwnerRead) -> dict:
    # Revenue strictly from ISSUED invoices (excludes draft & cancelled).
    # Cash strictly from completed payments (excludes pending & failed).
    # Subsidies strictly separate from rental revenue.
    all_bills = await database.bills.find({}).to_list(length=5000)
    issued_bills = [b for b in all_bills if b.get("status") in ISSUED_STATUSES]
    all_payments = await database.payments.find({}).to_list(length=5000)
    completed_payments = [p for p in all_payments if p.get("status", "completed") == "completed"]
    expenses = await database.expenses.find({}).to_list(length=5000)
    fuel = await database.fuel_refills.find({}).to_list(length=5000)
    maint = await database.maintenance_records.find({}).to_list(length=5000)
    wages = await database.operator_wages.find({}).to_list(length=2000)
    loans = await database.loans.find({}).to_list(length=500)
    subsidies = await database.subsidy_applications.find({}).to_list(length=1000)
    machines = await database.machines.find({}).to_list(length=500)
    jobs = await database.jobs.find({}).to_list(length=2000)
    receivables = await get_receivables(database)

    billed_revenue = sum(int(b.get("amount_paise", 0)) for b in issued_bills)
    collected_cash = sum(int(p.get("amount_paise", 0)) for p in completed_payments)
    fuel_cost = sum(int(f.get("cost_paise", 0)) for f in fuel)
    maint_cost = sum(int(m.get("cost_paise", 0)) for m in maint)
    other_expenses = sum(int(e.get("amount_paise", 0)) for e in expenses)
    payroll_earned = sum(int(w.get("earned_paise", 0)) for w in wages)
    payroll_paid = sum(int(w.get("paid_paise", 0)) + int(w.get("advance_paise", 0)) for w in wages)
    total_expenses = fuel_cost + maint_cost + other_expenses + payroll_earned
    loan_remaining = sum(int(l.get("remaining_balance_paise", 0)) for l in loans if l.get("status") == "active")

    machine_stats = []
    for m in machines:
        mid = m["_id"]
        m_rev = sum(int(b.get("amount_paise", 0)) for b in issued_bills if mid in b.get("machine_ids", []))
        m_fuel = sum(int(f.get("cost_paise", 0)) for f in fuel if f.get("machine_id") == mid)
        m_maint = sum(int(x.get("cost_paise", 0)) for x in maint if x.get("machine_id") == mid)
        m_jobs = sum(1 for j in jobs if mid in j.get("machine_ids", []))
        machine_stats.append({
            "machine_id": str(mid), "code": m["code"], "name": m["name"],
            "machine_type": m["machine_type"], "availability_status": m.get("availability_status", "available"),
            "jobs_count": m_jobs, "meter_hours": float(m.get("current_meter_hours", 0)),
            "revenue_paise": m_rev, "fuel_cost_paise": m_fuel, "maintenance_cost_paise": m_maint,
            "net_profit_paise": m_rev - m_fuel - m_maint,
        })

    return {
        "financials": {
            "billed_revenue_paise": billed_revenue,
            "collected_cash_paise": collected_cash,
            "outstanding_receivables_paise": receivables["total_outstanding_paise"],
            "fuel_cost_paise": fuel_cost,
            "maintenance_cost_paise": maint_cost,
            "other_expenses_paise": other_expenses,
            "payroll_earned_paise": payroll_earned,
            "payroll_paid_paise": payroll_paid,
            "payroll_due_paise": max(0, payroll_earned - payroll_paid),
            "total_expenses_paise": total_expenses,
            "net_profit_paise": billed_revenue - total_expenses,
            "loan_remaining_paise": loan_remaining,
        },
        "subsidies_separate": {
            "applied_paise": sum(int(s.get("claimed_amount_paise", 0)) for s in subsidies),
            "approved_paise": sum(int(s.get("approved_amount_paise", 0)) for s in subsidies if s.get("status") in {"approved", "amount_received"}),
            "received_paise": sum(int(s.get("received_amount_paise", 0)) for s in subsidies),
            "pending_paise": sum(max(0, int(s.get("approved_amount_paise", 0)) - int(s.get("received_amount_paise", 0))) for s in subsidies if s.get("status") in {"approved", "amount_received"}),
        },
        "machinery": machine_stats,
        "village_dues": receivables["by_village"],
        "monthly_trends": _build_monthly_trends(issued_bills, completed_payments, expenses, fuel, maint, wages),
    }
