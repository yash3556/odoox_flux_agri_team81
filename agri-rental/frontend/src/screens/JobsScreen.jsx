import { useEffect, useState } from "react";

import {
  getJobs,
  getOperatorJobs,
  listOperators,
} from "../api";
import { useAuth } from "../auth/AuthContext";
import { localToday } from "../utils/date";
import { Button, Card, ErrorBanner, LoadingState, PageHeader } from "../components/ui";
import { Input, Select } from "../components/forms";
import CreateJobForm from "../components/jobs/CreateJobForm";
import JobCard from "../components/jobs/JobCard";

export default function JobsScreen() {
  const { token } = useAuth();
  const [operators, setOperators] = useState([]);
  const [operatorId, setOperatorId] = useState("");
  const [day, setDay] = useState(localToday);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [operatorData, jobData] = await Promise.all([
        listOperators(token),
        operatorId
          ? getOperatorJobs(token, operatorId, day)
          : getJobs(token),
      ]);
      setOperators(operatorData);
      setJobs(jobData);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [token]);

  function updateJob(updated) {
    setJobs((current) =>
      current.map((job) => (job.id === updated.id ? updated : job)),
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Scenario 3"
        title="Operator job workflow"
        description="Staff/admin job operations are shown; operator login and ownership are not available."
      />
      <ErrorBanner message={error} />
      <Card>
        <h2>Staff/admin operator filter</h2>
        <p>This is a management filter, not an authentication mechanism.</p>
        <div className="inline-controls">
          <Select
            label="Operator"
            value={operatorId}
            onChange={(event) => setOperatorId(event.target.value)}
            options={[["", "All jobs"], ...operators.map((item) => [item.id, item.name])]}
          />
          <Input label="Day" type="date" value={day} onChange={(event) => setDay(event.target.value)} />
          <Button onClick={load}>Load jobs</Button>
        </div>
      </Card>

      <CreateJobForm token={token} onSaved={load} />

      {loading ? <LoadingState /> : jobs.length === 0 ? (
        <Card><p>No jobs returned for this selection.</p></Card>
      ) : jobs.map((job) => (
        <JobCard key={job.id} job={job} token={token} onUpdated={updateJob} />
      ))}
    </>
  );
}
