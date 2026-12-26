import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { createJob, getReservations, listMachines, listOperators } from "../../api";
import { tEnum } from "../../i18n/helpers";
import { formatDateTime } from "../../utils/date";
import { Button, Card, EmptyState, ErrorBanner } from "../ui";
import { Input, Select } from "../forms";

export default function CreateJobForm({ token, onSaved, refreshKey = 0 }) {
  const { t } = useTranslation();
  const [allReservations, setAllReservations] = useState([]);
  const [machines, setMachines] = useState([]);
  const [operators, setOperators] = useState([]);
  const [reservationId, setReservationId] = useState("");
  const [manualMode, setManualMode] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadOptions() {
    setLoading(true); setError("");
    try {
      const [resData, machineData, opData] = await Promise.all([getReservations(token), listMachines(token), listOperators(token)]);
      setAllReservations(resData); setMachines(machineData); setOperators(opData);
      const available = resData.filter((item) => !item.has_job);
      setReservationId((curr) => (available.some((item) => item.id === curr) ? curr : (available[0]?.id || "")));
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { loadOptions(); }, [token, refreshKey]);

  const available = allReservations.filter((item) => !item.has_job);
  const machineLabel = (ids) => (ids || []).map((id) => machines.find((m) => m.id === id)?.code || id.slice(0, 6)).join(" + ");
  const operatorLabel = (id) => operators.find((o) => o.id === id)?.name || t("common.operator");

  async function submit(event) {
    event.preventDefault();
    if (!reservationId.trim()) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await createJob(token, reservationId.trim());
      setNotice(t("jobs.createJob")); setReservationId("");
      await loadOptions(); onSaved();
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  return (
    <Card>
      <div className="card-heading">
        <div><h2>{t("jobs.createFromRes")}</h2><p>{t("jobs.createFromResSub")}</p></div>
        <button type="button" className="link-button" onClick={() => setManualMode((v) => !v)}>{manualMode ? t("jobs.useList") : t("jobs.enterManual")}</button>
      </div>
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      {manualMode ? (
        <form onSubmit={submit} className="inline-controls">
          <Input label={t("jobs.reservationId")} value={reservationId} onChange={(e) => setReservationId(e.target.value)} placeholder={t("jobs.pasteId")} required />
          <Button disabled={busy}>{busy ? t("jobs.creating") : t("jobs.createJob")}</Button>
        </form>
      ) : loading ? <p>{t("common.loading")}</p> : available.length === 0 ? (
        <EmptyState
          title={allReservations.length === 0 ? t("jobs.noResExist") : t("jobs.allResHaveJobs")}
          description={t("jobs.noJobsYet")}
          action={<div className="inline-controls"><Link className="text-link" to="/app/bookings">{t("jobs.createBookingLink")}</Link><Link className="text-link" to="/app/scheduling">{t("jobs.openSchedulingLink")}</Link><button type="button" className="link-button" onClick={loadOptions}>{t("common.refresh")}</button></div>}
        />
      ) : (
        <form onSubmit={submit} className="inline-controls" style={{ flexWrap: "wrap", alignItems: "end" }}>
          <div style={{ flex: "1 1 380px", minWidth: 260 }}>
            <Select label={t("jobs.scheduledResLabel", { count: available.length })} value={reservationId} onChange={(e) => setReservationId(e.target.value)} options={available.map((r) => [r.id, `${tEnum(t, r.rental_type)} · ${r.village} · ${formatDateTime(r.starts_at)} · ${machineLabel(r.machine_ids)} · ${operatorLabel(r.operator_id)}`])} required />
          </div>
          <Button disabled={busy || !reservationId}>{busy ? t("jobs.creating") : t("jobs.createJob")}</Button>
          <button type="button" className="link-button" onClick={loadOptions}>{t("common.refresh")}</button>
        </form>
      )}
    </Card>
  );
}
