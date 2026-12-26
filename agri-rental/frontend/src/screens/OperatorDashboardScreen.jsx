import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getOperatorMeDashboard } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import JobCard from "../components/jobs/JobCard";

export default function OperatorDashboardScreen() {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { setData(await getOperatorMeDashboard(token)); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  if (loading) return <LoadingState />;

  return (
    <>
      <PageHeader
        eyebrow={t("screens.operatorEyebrow")}
        title={data?.operator?.name || t("screens.operatorTitle")}
        description={t("screens.operatorSub")}
      />
      <ErrorBanner message={error} />
      {data && (
        <>
          <div className="summary-grid">
            <Card><small>{t("page.assignedJobs")}</small><strong>{data.summary.total_jobs}</strong></Card>
            <Card><small>{t("page.completedCount")}</small><strong>{data.summary.completed_jobs}</strong></Card>
            <Card><small>{t("page.wagesEarned")}</small><strong>{fmt(data.summary.total_earned_paise)}</strong></Card>
            <Card><small>{t("page.outstandingWages")}</small><strong>{fmt(data.summary.outstanding_wage_paise)}</strong></Card>
          </div>
          {(data.maintenance_alerts || []).length > 0 && (
            <Card>
              <h2>{t("page.maintenanceAlerts", { count: data.maintenance_alerts.length })}</h2>
              {data.maintenance_alerts.map((a) => (
                <div className="list-row" key={a.machine_id}>
                  <div><strong>{a.code} — {a.name}</strong><p>{a.current_hours} hrs / {a.due_hours} hrs</p></div>
                  <StatusBadge tone="warning">{a.status}</StatusBadge>
                </div>
              ))}
            </Card>
          )}
          <h2>{t("page.myAssignedJobs")}</h2>
          {(data.jobs || []).length === 0 ? <EmptyState title={t("page.noJobsAssigned")} description={t("page.noJobsAssignedSub")} /> : data.jobs.map((job) => (
            <JobCard key={job.id} job={job} token={token} userRole="operator" onUpdated={load} />
          ))}
        </>
      )}
    </>
  );
}
