import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getJobs, getOperatorJobs, listOperators } from "../api";
import { useAuth } from "../auth/AuthContext";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "../components/ui";
import { Input, Select } from "../components/forms";
import CreateJobForm from "../components/jobs/CreateJobForm";
import JobCard from "../components/jobs/JobCard";

export default function JobsScreen() {
  const { token, user } = useAuth();
  const { t } = useTranslation();
  const [operators, setOperators] = useState([]);
  const [operatorId, setOperatorId] = useState("");
  const [day, setDay] = useState("");
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  async function load(nextOp = operatorId, nextDay = day) {
    setLoading(true);
    setError("");
    try {
      const [operatorData, jobData] = await Promise.all([
        listOperators(token),
        nextOp ? getOperatorJobs(token, nextOp, nextDay) : getJobs(token, "", nextDay),
      ]);
      setOperators(operatorData);
      setJobs(jobData);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(operatorId, day); }, [token, operatorId, day]);

  function updateJob(updated) {
    setJobs((current) => current.map((job) => (job.id === updated.id ? updated : job)));
  }

  const selectedOperator = operators.find((o) => o.id === operatorId);

  return (
    <>
      <PageHeader eyebrow={t("screens.jobsEyebrow")} title={t("screens.jobsTitle")} description={t("screens.jobsSub")} />
      <ErrorBanner message={error} />
      <Card>
        <h2>{t("jobs.filterJobs")}</h2>
        <div className="inline-controls" style={{ flexWrap: "wrap", alignItems: "end" }}>
          <Select label={t("common.operator")} value={operatorId} onChange={(e) => setOperatorId(e.target.value)} options={[["", t("jobs.allJobs")], ...operators.map((item) => [item.id, `${item.employee_code} · ${item.name}`])]} />
          <Input label={t("jobs.dateOptional")} type="date" value={day} onChange={(e) => setDay(e.target.value)} />
          {day && <button type="button" className="link-button" onClick={() => setDay("")}>{t("common.clearDate")}</button>}
          <Button onClick={() => load(operatorId, day)}>{t("common.refresh")}</Button>
        </div>
      </Card>

      <CreateJobForm token={token} onSaved={() => { setRefreshKey((k) => k + 1); load(operatorId, day); }} refreshKey={refreshKey} />

      {loading ? <LoadingState /> : jobs.length === 0 ? (
        <Card>
          <EmptyState
            title={t("jobs.noJobsFound")}
            description={selectedOperator || day ? `${selectedOperator ? selectedOperator.name : t("jobs.allJobs")}${day ? ` · ${day}` : ""}` : t("jobs.noJobsYet")}
            action={(selectedOperator || day) && (
              <button type="button" className="link-button" onClick={() => { setOperatorId(""); setDay(""); }}>
                {t("jobs.showAllDates")}
              </button>
            )}
          />
        </Card>
      ) : jobs.map((job) => (
        <JobCard key={job.id} job={job} token={token} userRole={user?.role} onUpdated={updateJob} />
      ))}
    </>
  );
}
