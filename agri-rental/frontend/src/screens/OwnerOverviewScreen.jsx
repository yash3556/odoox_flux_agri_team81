import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getOwnerOverview } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { HorizontalBarChart, MonthlyBarChart, SubsidyPipelineChart } from "../components/AnalyticsCharts";
import { Card, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";

export default function OwnerOverviewScreen({ section = "overview" }) {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getOwnerOverview(token)
      .then((res) => active && setData(res))
      .catch((err) => active && setError(err.message))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, [token]);

  if (loading) return <LoadingState />;
  const f = data?.financials || {};
  const s = data?.subsidies_separate || {};
  const titleKey = section === "machinery" ? "screens.ownerMachinery" : section === "receivables" ? "screens.ownerReceivables" : section === "pnl" ? "screens.ownerPnl" : "screens.ownerTitle";

  return (
    <>
      <PageHeader eyebrow={t("screens.ownerEyebrow")} title={t(titleKey)} description={t("screens.ownerSub")} />
      <ErrorBanner message={error} />

      <div className="summary-grid">
        <Card><small>{t("page.billedRevenue")}</small><strong>{fmt(f.billed_revenue_paise)}</strong></Card>
        <Card><small>{t("page.cashCollected")}</small><strong>{fmt(f.collected_cash_paise)}</strong></Card>
        <Card><small>{t("page.outstandingRec")}</small><strong>{fmt(f.outstanding_receivables_paise)}</strong></Card>
        <Card><small>{t("page.totalOpExpenses")}</small><strong>{fmt(f.total_expenses_paise)}</strong></Card>
        <Card><small>{t("page.netOpProfit")}</small><strong>{fmt(f.net_profit_paise)}</strong></Card>
        <Card><small>{t("page.loanRemaining")}</small><strong>{fmt(f.loan_remaining_paise)}</strong></Card>
      </div>

      <MonthlyBarChart title={t("charts.monthlyTitle")} subtitle={t("charts.monthlySubtitle")} data={data?.monthly_trends || []} />

      <div className="charts-grid">
        <HorizontalBarChart
          title={t("charts.expenseBreakdown")} subtitle={t("charts.expenseBreakdownSub")} showShare
          items={[
            { key: "fuel", label: t("charts.fuel"), value: f.fuel_cost_paise || 0 },
            { key: "maintenance", label: t("charts.maintenance"), value: f.maintenance_cost_paise || 0 },
            { key: "salary", label: t("charts.payroll"), value: f.payroll_earned_paise || 0 },
            { key: "other", label: t("charts.otherExpenses"), value: f.other_expenses_paise || 0 },
          ].filter((i) => i.value > 0)}
          formatValue={fmt}
        />
        <HorizontalBarChart
          title={t("charts.villageDues")} subtitle={t("charts.villageDuesSub")}
          items={(data?.village_dues || []).slice(0, 6).map((v) => ({ key: v.village, label: v.village, value: v.outstanding_paise }))}
          formatValue={fmt}
        />
        <SubsidyPipelineChart applied={s.applied_paise || 0} approved={s.approved_paise || 0} received={s.received_paise || 0} pending={s.pending_paise || 0} />
      </div>

      <Card>
        <h2>{t("page.subsidiesSeparate")}</h2>
        <div className="summary-grid">
          <Card><small>{t("charts.stageApplied")}</small><strong>{fmt(s.applied_paise)}</strong></Card>
          <Card><small>{t("charts.stageApproved")}</small><strong>{fmt(s.approved_paise)}</strong></Card>
          <Card><small>{t("charts.stageReceived")}</small><strong>{fmt(s.received_paise)}</strong></Card>
          <Card><small>{t("charts.stagePending")}</small><strong>{fmt(s.pending_paise)}</strong></Card>
        </div>
      </Card>

      <Card>
        <h2>{t("page.machineryProfitCount", { count: data?.machinery?.length || 0 })}</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>{t("common.code")}</th><th>{t("common.machine")}</th><th>{t("common.jobs")}</th><th>{t("common.hours")}</th><th>{t("common.revenue")}</th><th>{t("common.fuel")}</th><th>{t("common.maint")}</th><th>{t("common.netProfit")}</th><th>{t("common.status")}</th></tr></thead>
            <tbody>
              {(data?.machinery || []).map((m) => (
                <tr key={m.machine_id}>
                  <td><strong>{m.code}</strong></td><td>{m.name}</td><td>{m.jobs_count}</td><td>{m.meter_hours}</td>
                  <td>{fmt(m.revenue_paise)}</td><td>{fmt(m.fuel_cost_paise)}</td><td>{fmt(m.maintenance_cost_paise)}</td>
                  <td><strong>{fmt(m.net_profit_paise)}</strong></td>
                  <td><StatusBadge tone={m.availability_status === "available" ? "success" : "warning"}>{m.availability_status}</StatusBadge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="screen-grid screen-grid--two">
        <Card>
          <h2>{t("page.villageDuesTitle")}</h2>
          {(data?.village_dues || []).length === 0 ? <p>{t("page.noVillageDues")}</p> : data.village_dues.map((v) => (
            <div className="list-row" key={v.village}><strong>{v.village}</strong><span>{fmt(v.outstanding_paise)}</span></div>
          ))}
        </Card>
        <Card>
          <h2>{t("page.monthlyTrends")}</h2>
          {(data?.monthly_trends || []).length === 0 ? <p>{t("page.noMonthlyYet")}</p> : data.monthly_trends.map((m) => (
            <div className="list-row" key={m.month}>
              <strong>{m.month}</strong>
              <span>{t("charts.billed")} {fmt(m.revenue_paise)} · {t("charts.cashIn")} {fmt(m.collected_paise)} · {t("charts.expenses")} {fmt(m.expense_paise)}</span>
            </div>
          ))}
        </Card>
      </div>
    </>
  );
}
