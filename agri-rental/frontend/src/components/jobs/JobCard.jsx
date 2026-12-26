import { useState } from "react";
import { useTranslation } from "react-i18next";

import { tEnum } from "../../i18n/helpers";
import { Card, StatusBadge } from "../ui";
import { formatDateTime, formatTime } from "../../utils/date";
import JobActions from "./JobActions";
import FuelPanel from "./FuelPanel";
import BillDetails from "./BillDetails";

export default function JobCard({ job, token, userRole = "admin", onUpdated }) {
  const { t } = useTranslation();
  const [showFuel, setShowFuel] = useState(false);
  const machinesText = job.machine_labels && job.machine_labels.length > 0 ? job.machine_labels.join(" + ") : `${job.machine_ids.length}`;
  const rateText = job.agreed_rate_paise != null && job.agreed_rate_basis ? `₹${(job.agreed_rate_paise / 100).toFixed(0)} / ${tEnum(t, job.agreed_rate_basis)}` : "—";

  return (
    <Card className="job-card">
      <div className="job-card__header">
        <div>
          <StatusBadge tone={job.status === "completed" ? "success" : "neutral"}>{job.status}</StatusBadge>
          <h2>{tEnum(t, job.rental_type)}</h2>
          <p>{job.village}{job.field_name ? ` · ${job.field_name}` : ""} · {formatDateTime(job.scheduled_starts_at)}</p>
          <p>
            <strong>{t("common.farmer")}:</strong> {job.farmer_name || job.farmer_id?.slice(0, 8)}{job.farmer_mobile ? ` (${job.farmer_mobile})` : ""}
            {" · "}
            <strong>{t("common.operator")}:</strong> {job.operator_name || job.operator_id?.slice(0, 8)}
          </p>
        </div>
        <strong>{formatTime(job.scheduled_starts_at)}</strong>
      </div>

      <dl className="job-details">
        <div><dt>{t("common.machines")}</dt><dd>{machinesText}</dd></div>
        <div><dt>{t("common.rate")}</dt><dd>{rateText}</dd></div>
        <div><dt>{t("jobs.startEndMeter")}</dt><dd>{job.start_hour_meter ?? "—"} / {job.end_hour_meter ?? "—"}</dd></div>
        <div><dt>{t("jobs.actualAreaShort")}</dt><dd>{job.actual_area_acres != null ? `${job.actual_area_acres} ac` : "—"}</dd></div>
      </dl>

      {job.completion_photo && <p className="hint">{job.completion_photo.media_type} · {Math.round((job.completion_photo.size_bytes || 0) / 1024)} KB</p>}
      {job.farmer_confirmation && (
        <p className="hint">
          <strong>{job.farmer_confirmation.confirmed ? t("jobs.farmerConfirms") : t("jobs.farmerRejects")}</strong> · {job.farmer_confirmation.confirmed_by}
          {job.farmer_confirmation.remarks ? ` — ${job.farmer_confirmation.remarks}` : ""}
        </p>
      )}
      {(job.delay_reports || []).length > 0 && (
        <div className="notice-banner">{job.delay_reports.length}: {job.delay_reports[job.delay_reports.length - 1].reason} ({job.delay_reports[job.delay_reports.length - 1].estimated_delay_minutes} min)</div>
      )}

      <JobActions job={job} token={token} userRole={userRole} onUpdated={onUpdated} />

      <button className="link-button" onClick={() => setShowFuel((value) => !value)}>
        {showFuel ? t("jobs.hideDiesel") : t("jobs.dieselHistory")}
      </button>
      {showFuel && <FuelPanel job={job} token={token} />}
      {job.status === "completed" && job.bill_id && <BillDetails token={token} billId={job.bill_id} />}
    </Card>
  );
}
