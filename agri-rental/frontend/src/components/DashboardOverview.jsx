import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Briefcase,
  CalendarDays,
  Clock,
  MapPin,
  Receipt,
  RefreshCw,
  Tractor,
  UserCheck,
  Users,
} from "lucide-react";

import { useAuth } from "../auth/AuthContext";
import { getAdminSummary, getQueue } from "../api";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import CountUp from "./CountUp";
import { DonutChart, HorizontalBarChart, MonthlyBarChart } from "./AnalyticsCharts";
import { Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "./ui";

function KpiCard({ label, value, hint, icon: Icon, tone = "green", to, format }) {
  const inner = (
    <div className={`kpi-card kpi-card--${tone}`}>
      <div className="kpi-card__top">
        <span className="kpi-card__label">{label}</span>
        <span className="kpi-card__icon" aria-hidden="true">
          <Icon size={18} />
        </span>
      </div>
      <strong className="kpi-card__value">
        <CountUp value={value} format={format} />
      </strong>
      <small className="kpi-card__hint">{hint}</small>
    </div>
  );
  return to ? <Link to={to} className="kpi-card-link">{inner}</Link> : inner;
}

export default function DashboardOverview() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (paise) => formatMoney(paise, { lang: i18n.language });
  const [summary, setSummary] = useState(null);
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  function load() {
    setLoading(true);
    setError("");
    Promise.all([getAdminSummary(token), getQueue(token)])
      .then(([sum, q]) => {
        setSummary(sum);
        setQueue(q);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, [token]);

  const hour = new Date().getHours();
  const greeting =
    hour < 12 ? t("overview.morning") : hour < 17 ? t("overview.afternoon") : t("overview.evening");
  const charts = summary?.charts || {};
  const openIncidents = summary?.open_incidents ?? 0;
  const incompleteBookings = summary?.incomplete_bookings ?? 0;
  const draftInvoices = summary?.draft_invoices ?? 0;

  return (
    <>
      <div className="overview-header-row">
        <PageHeader
          eyebrow={t("overview.eyebrow")}
          title={`${greeting}, ${user?.name || "Admin"}`}
          description={t("overview.subtitle")}
        />
        <button type="button" className="refresh-pill" onClick={load} disabled={loading}>
          <RefreshCw size={15} /> {t("common.refresh")}
        </button>
      </div>
      <ErrorBanner message={error} />
      {loading ? (
        <LoadingState label={t("common.loading")} />
      ) : (
        <>
          <section className="kpi-grid" aria-label={t("overview.eyebrow")}>
            <KpiCard label={t("overview.farmers")} value={summary?.total_farmers ?? 0} hint={t("overview.hintVillages", { count: summary?.total_villages ?? 0 })} icon={Users} tone="green" to="/app/farmers" />
            <KpiCard label={t("overview.fleet")} value={`${summary?.available_machinery ?? 0} / ${summary?.total_machinery ?? 0}`} hint={t("overview.hintMachinesReady")} icon={Tractor} tone="green" to="/app/machinery" />
            <KpiCard label={t("overview.operators")} value={summary?.total_operators ?? 0} hint={t("overview.hintOperators")} icon={UserCheck} tone="teal" to="/app/operators" />
            <KpiCard label={t("overview.villages")} value={summary?.total_villages ?? 0} hint={t("overview.hintIndore")} icon={MapPin} tone="teal" to="/app/villages" />
            <KpiCard label={t("overview.bookings")} value={summary?.active_bookings ?? 0} hint={incompleteBookings > 0 ? t("overview.hintBookingsIncomplete", { count: incompleteBookings }) : t("overview.hintBookingsOk")} icon={CalendarDays} tone="blue" to="/app/bookings" />
            <KpiCard label={t("overview.jobs")} value={(summary?.pending_jobs ?? 0) + (summary?.completed_jobs ?? 0)} hint={t("overview.hintJobs", { pending: summary?.pending_jobs ?? 0, done: summary?.completed_jobs ?? 0 })} icon={Briefcase} tone="blue" to="/app/jobs" />
            <KpiCard label={t("overview.revenue")} value={summary?.billed_revenue_paise ?? 0} format={fmt} hint={t("overview.hintCollected", { amount: fmt(summary?.collected_cash_paise) })} icon={Receipt} tone="green" to="/app/billing" />
            <KpiCard label={t("overview.dues")} value={summary?.outstanding_amount_paise ?? 0} format={fmt} hint={t("overview.hintDues", { unpaid: summary?.outstanding_invoices ?? 0, draft: draftInvoices })} icon={Clock} tone={(summary?.outstanding_amount_paise ?? 0) > 0 ? "amber" : "neutral"} to="/app/payments" />
            <KpiCard label={t("overview.incidents")} value={openIncidents} hint={openIncidents > 0 ? t("overview.hintIncidentsOpen") : t("overview.hintIncidentsOk")} icon={AlertTriangle} tone={openIncidents > 0 ? "red" : "neutral"} to="/app/incidents" />
          </section>

          <MonthlyBarChart
            title={t("charts.monthlyTitle")}
            subtitle={t("charts.monthlySubtitle")}
            data={charts.monthly_trends || []}
          />
          {(charts.monthly_trends || []).length === 0 && (
            <div className="inline-controls" style={{ marginBottom: 18 }}>
              <Link className="text-link" to="/app/expenses">{t("overview.addExpense")}</Link>
              <Link className="text-link" to="/app/bookings">{t("overview.createBooking")}</Link>
              <Link className="text-link" to="/app/machinery">{t("overview.addTractor")}</Link>
              <Link className="text-link" to="/app/payments">{t("overview.recordPayment")}</Link>
            </div>
          )}

          <div className="charts-grid">
            <DonutChart
              title={t("charts.machineryByStatus")}
              subtitle={t("charts.machineryByStatusSub")}
              items={charts.machinery_by_status || []}
            />
            <DonutChart
              title={t("charts.bookingsByStatus")}
              subtitle={t("charts.bookingsByStatusSub")}
              items={charts.bookings_by_status || []}
            />
            <HorizontalBarChart
              title={t("charts.fleetByCategory")}
              subtitle={t("charts.fleetByCategorySub")}
              items={charts.machinery_by_type || []}
            />
            <HorizontalBarChart
              title={t("charts.topVillages")}
              subtitle={t("charts.topVillagesSub")}
              items={charts.top_villages || []}
            />
            <HorizontalBarChart
              title={t("charts.jobsByStatus")}
              subtitle={t("charts.jobsByStatusSub")}
              items={charts.jobs_by_status || []}
            />
          </div>

          <Card>
            <div className="card-heading">
              <div><h2>{t("overview.readyQueue")}</h2><p>{t("overview.queueSubtitle")}</p></div>
              <Link className="text-link" to="/app/scheduling">{t("overview.openScheduling")}</Link>
            </div>
            {queue.length === 0 ? (
              <EmptyState title={t("overview.queueClear")} description={t("overview.queueEmpty")} />
            ) : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>#</th><th>{t("common.farmer")}</th><th>{t("common.service")}</th><th>{t("common.village")}</th><th>{t("common.date")}</th></tr></thead>
                  <tbody>
                    {queue.slice(0, 8).map((entry) => (
                      <tr key={entry.request.id}>
                        <td>{entry.position}</td>
                        <td>{entry.request.contact_name || t("common.missing")}</td>
                        <td>{entry.request.rental_type ? tEnum(t, entry.request.rental_type) : t("common.notSet")}</td>
                        <td>{entry.request.village || "—"}</td>
                        <td>{entry.request.requested_date || t("common.notSet")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}
    </>
  );
}
