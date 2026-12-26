import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { acceptJob, completeJob, confirmFarmer, recordReadings, reportJobDelay, startJob, uploadCompletionPhoto } from "../../api";
import { Button, ErrorBanner } from "../ui";
import { FormGrid, Input, TextArea } from "../forms";

export default function JobActions({ job, token, userRole = "admin", onUpdated }) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showDelay, setShowDelay] = useState(false);
  const isStaff = userRole === "admin" || userRole === "staff";

  async function run(action) {
    setBusy(true); setError("");
    try { onUpdated(await action()); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function start(event) {
    event.preventDefault();
    await run(() => startJob(token, job.id, Number(new FormData(event.currentTarget).get("start_meter"))));
  }

  async function readings(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => recordReadings(token, job.id, { end_hour_meter: Number(form.get("end_meter")), actual_area_acres: Number(form.get("area")) }));
  }

  async function photo(event) {
    event.preventDefault();
    const file = event.currentTarget.elements.file.files[0];
    if (file) await run(() => uploadCompletionPhoto(token, job.id, file));
  }

  async function delay(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => reportJobDelay(token, job.id, { reason: form.get("reason"), estimated_delay_minutes: Number(form.get("minutes") || 0) }));
    setShowDelay(false);
  }

  async function confirm(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => confirmFarmer(token, job.id, { confirmed: form.get("confirmed") === "yes", confirmed_by: form.get("confirmed_by"), remarks: form.get("remarks") || null }));
  }

  return (
    <div className="job-actions">
      <ErrorBanner message={error} />
      {(job.status === "scheduled" || job.status === "assigned") && (
        <div className="inline-controls" style={{ marginBottom: 10 }}>
          <Button disabled={busy} onClick={() => run(() => acceptJob(token, job.id))}>{t("jobs.acceptJob")}</Button>
        </div>
      )}
      {(job.status === "scheduled" || job.status === "assigned" || job.status === "accepted") && (
        <form onSubmit={start}>
          <FormGrid><Input label={t("jobs.startMeter")} name="start_meter" type="number" min="0" step="0.1" required /></FormGrid>
          <Button disabled={busy}>{t("jobs.startJob")}</Button>
        </form>
      )}
      {job.status === "in_progress" && (
        <>
          <form onSubmit={readings}>
            <FormGrid>
              <Input label={t("jobs.endMeter")} name="end_meter" type="number" min="0" step="0.1" required />
              <Input label={t("jobs.actualArea")} name="area" type="number" min="0.01" step="0.01" required />
            </FormGrid>
            <Button disabled={busy}>{t("jobs.saveReadings")}</Button>
          </form>
          <form onSubmit={photo}>
            <Input label={t("jobs.completionPhoto")} name="file" type="file" accept="image/jpeg,image/png" required />
            <Button disabled={busy}>{t("jobs.uploadPhoto")}</Button>
          </form>
          {isStaff && (
            <>
              <div className="notice-banner">{t("jobs.manualConfirmNote")}</div>
              <form onSubmit={confirm}>
                <FormGrid>
                  <Input label={t("jobs.farmerNameStaff")} name="confirmed_by" required />
                  <select name="confirmed"><option value="yes">{t("jobs.farmerConfirms")}</option><option value="no">{t("jobs.farmerRejects")}</option></select>
                </FormGrid>
                <TextArea label={t("common.notes")} name="remarks" />
                <Button disabled={busy}>{t("jobs.saveConfirm")}</Button>
              </form>
            </>
          )}
        </>
      )}
      {isStaff && job.status === "awaiting_confirmation" && (
        <Button disabled={busy} onClick={() => run(() => completeJob(token, job.id))}>{t("jobs.completeAndBill")}</Button>
      )}
      {job.status !== "completed" && (
        <div className="inline-controls" style={{ marginTop: 10 }}>
          <button type="button" className="link-button" onClick={() => setShowDelay((v) => !v)}>{showDelay ? t("jobs.hideDelay") : t("jobs.reportDelay")}</button>
          <Link className="text-link" to={userRole === "operator" ? "/operator/incidents" : "/app/incidents"}>{t("jobs.reportBreakdown")}</Link>
        </div>
      )}
      {showDelay && (
        <form onSubmit={delay} style={{ marginTop: 10 }}>
          <FormGrid>
            <Input label={t("jobs.delayReason")} name="reason" minLength={3} required />
            <Input label={t("jobs.estDelay")} name="minutes" type="number" min="0" defaultValue="30" required />
          </FormGrid>
          <Button disabled={busy}>{t("jobs.saveDelay")}</Button>
        </form>
      )}
    </div>
  );
}
