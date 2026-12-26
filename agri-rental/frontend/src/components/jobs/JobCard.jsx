import { useState } from "react";

import { Card, StatusBadge } from "../ui";
import { formatDateTime, formatTime } from "../../utils/date";
import JobActions from "./JobActions";
import FuelPanel from "./FuelPanel";
import BillDetails from "./BillDetails";

export default function JobCard({ job, token, onUpdated }) {
  const [showFuel, setShowFuel] = useState(false);
  return (
    <Card className="job-card">
      <div className="job-card__header">
        <div>
          <StatusBadge tone={job.status === "completed" ? "success" : "neutral"}>
            {job.status.replaceAll("_", " ")}
          </StatusBadge>
          <h2>{job.rental_type.replaceAll("_", " ")}</h2>
          <p>{job.village} · {formatDateTime(job.scheduled_starts_at)}</p>
        </div>
        <strong>{formatTime(job.scheduled_starts_at)}</strong>
      </div>

      <dl className="job-details">
        <div><dt>Machines</dt><dd>{job.machine_ids.length}</dd></div>
        <div><dt>Start meter</dt><dd>{job.start_hour_meter ?? "Not recorded"}</dd></div>
        <div><dt>End meter</dt><dd>{job.end_hour_meter ?? "Not recorded"}</dd></div>
        <div><dt>Actual area</dt><dd>{job.actual_area_acres ?? "Not recorded"}</dd></div>
      </dl>

      <JobActions job={job} token={token} onUpdated={onUpdated} />

      <button className="link-button" onClick={() => setShowFuel((value) => !value)}>
        {showFuel ? "Hide diesel" : "Diesel refill and history"}
      </button>
      {showFuel && <FuelPanel job={job} token={token} />}

      {job.status === "completed" && job.bill_id && (
        <BillDetails token={token} billId={job.bill_id} />
      )}
    </Card>
  );
}
