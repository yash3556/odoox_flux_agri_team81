import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createIncident, listIncidents, listMachines, updateIncident } from "../api";
import { useAuth } from "../auth/AuthContext";
import { tEnum } from "../i18n/helpers";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select, TextArea } from "../components/forms";

export default function IncidentScreen() {
  const { token, user } = useAuth();
  const { t } = useTranslation();
  const [incidents, setIncidents] = useState([]);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canResolve = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [inc, m] = await Promise.all([listIncidents(token), listMachines(token)]);
      setIncidents(inc); setMachines(m);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function report(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setError(""); setNotice(""); const f = new FormData(formEl);
    try {
      const res = await createIncident(token, {
        machine_id: f.get("machine_id"), incident_type: f.get("incident_type"),
        severity: f.get("severity"), location: f.get("location") || null, description: f.get("description"),
      });
      formEl.reset();
      setNotice(`${t("page.reportIncident")} (${res.affected_reservation_ids.length})`);
      await load();
    } catch (err) { setError(err.message); }
  }

  async function resolve(id) {
    setError(""); setNotice("");
    try {
      await updateIncident(token, id, { status: "closed", mark_machine_available: true, recovery_notes: "Resolved and cleared for operation." });
      setNotice(tEnum(t, "closed")); await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.incidentsEyebrow")} title={t("screens.incidentsTitle")} description={t("screens.incidentsSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <Card>
        <h2>{t("page.reportIncident")}</h2>
        <form onSubmit={report}>
          <FormGrid>
            <Select label={t("common.machine")} name="machine_id" options={machines.map((m) => [m.id, `${m.code} · ${m.name}`])} />
            <Select label={t("common.type")} name="incident_type" options={[["breakdown", tEnum(t, "breakdown")], ["stuck_in_field", tEnum(t, "stuck_in_field")], ["hydraulic_leak", tEnum(t, "hydraulic_leak")], ["electrical", tEnum(t, "electrical")], ["accident", tEnum(t, "accident")], ["other", tEnum(t, "other")]]} />
            <Select label={t("common.severity")} name="severity" options={[["high", tEnum(t, "high")], ["critical", tEnum(t, "critical")], ["medium", tEnum(t, "medium")], ["low", tEnum(t, "low")]]} />
            <Input label={t("page.locationVillage")} name="location" />
          </FormGrid>
          <TextArea label={t("common.description")} name="description" required />
          <Button disabled={machines.length === 0}>{t("page.reportQuarantine")}</Button>
        </form>
      </Card>

      <Card>
        <h2>{t("page.incidentHistory", { count: incidents.length })}</h2>
        {loading ? <LoadingState /> : incidents.length === 0 ? <EmptyState title={t("page.noIncidents")} description={t("page.noIncidentsSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.machine")}</th><th>{t("common.type")}</th><th>{t("common.severity")}</th><th>{t("page.affectedBookings")}</th><th>{t("common.status")}</th><th>{t("common.action")}</th></tr></thead>
              <tbody>{incidents.map((i) => (
                <tr key={i.id}>
                  <td><strong>{i.machine_code}</strong></td><td>{tEnum(t, i.incident_type)}</td><td>{tEnum(t, i.severity)}</td>
                  <td>{i.affected_reservation_ids?.length ?? 0}</td>
                  <td><StatusBadge tone={i.status === "closed" || i.status === "resolved" ? "success" : "warning"}>{i.status}</StatusBadge></td>
                  <td>{canResolve && i.status !== "closed" ? <button className="link-button" onClick={() => resolve(i.id)}>{t("page.closeRelease")}</button> : i.description}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
