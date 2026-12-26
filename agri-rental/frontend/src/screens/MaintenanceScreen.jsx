import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createMaintenance, listMachines, listMaintenance, listMaintenanceAlerts, updateMaintenance } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function MaintenanceScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [records, setRecords] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [r, a, m] = await Promise.all([listMaintenance(token), listMaintenanceAlerts(token), listMachines(token)]);
      setRecords(r); setAlerts(a); setMachines(m);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function add(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setError(""); setNotice(""); const f = new FormData(formEl);
    try {
      await createMaintenance(token, {
        machine_id: f.get("machine_id"), work_type: f.get("work_type"),
        description: f.get("description"), mechanic_name: f.get("mechanic_name") || null,
        spare_parts: f.get("spare_parts") || null,
        cost_paise: Math.round(Number(f.get("cost") || 0) * 100),
        status: f.get("status"),
      });
      formEl.reset(); setNotice(t("page.saveWorkOrder")); await load();
    } catch (err) { setError(err.message); }
  }

  async function complete(id) {
    try { await updateMaintenance(token, id, { status: "completed" }); setNotice(tEnum(t, "completed")); await load(); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.maintenanceEyebrow")} title={t("screens.maintenanceTitle")} description={t("screens.maintenanceSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <Card>
        <h2>{t("page.maintenanceAlerts", { count: alerts.length })}</h2>
        {alerts.length === 0 ? <p>{t("page.allWithinService")}</p> : alerts.map((a) => (
          <div className="list-row" key={a.machine_id}>
            <div><strong>{a.code} — {a.name}</strong><p>{a.current_meter_hours} hrs / {a.next_service_due_hours ?? "—"} hrs</p></div>
            <StatusBadge tone={a.severity === "critical" ? "warning" : "neutral"}>{`${tEnum(t, a.availability_status)} · ${tEnum(t, a.severity)}`}</StatusBadge>
          </div>
        ))}
      </Card>

      {canEdit && (
        <Card>
          <h2>{t("page.createWorkOrder")}</h2>
          <form onSubmit={add}>
            <FormGrid>
              <Select label={t("common.machine")} name="machine_id" options={machines.map((m) => [m.id, `${m.code} · ${m.name}`])} />
              <Select label={t("page.workType")} name="work_type" options={[["scheduled_service", tEnum(t, "scheduled_service")], ["repair", tEnum(t, "repair")], ["inspection", tEnum(t, "inspection")], ["parts_replacement", tEnum(t, "parts_replacement")]]} />
              <Input label={t("common.description")} name="description" required />
              <Input label={t("common.mechanic")} name="mechanic_name" />
              <Input label={t("page.spareParts")} name="spare_parts" />
              <Input label={t("page.costRupees")} name="cost" type="number" min="0" defaultValue="0" />
              <Select label={t("common.status")} name="status" options={[["scheduled", tEnum(t, "scheduled")], ["in_progress", tEnum(t, "in_progress")], ["completed", tEnum(t, "completed")]]} />
            </FormGrid>
            <Button disabled={machines.length === 0}>{t("page.saveWorkOrder")}</Button>
          </form>
        </Card>
      )}

      <Card>
        <h2>{t("page.maintenanceHistory", { count: records.length })}</h2>
        {loading ? <LoadingState /> : records.length === 0 ? <EmptyState title={t("page.noMaintenance")} description={t("page.noMaintenanceSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.machine")}</th><th>{t("common.type")}</th><th>{t("common.description")}</th><th>{t("common.cost")}</th><th>{t("common.status")}</th><th>{t("common.action")}</th></tr></thead>
              <tbody>{records.map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.machine_code}</strong></td><td>{tEnum(t, r.work_type)}</td><td>{r.description}</td>
                  <td>{fmt(r.cost_paise)}</td>
                  <td><StatusBadge tone={r.status === "completed" ? "success" : "warning"}>{r.status}</StatusBadge></td>
                  <td>{canEdit && r.status !== "completed" ? <button className="link-button" onClick={() => complete(r.id)}>{t("page.markDone")}</button> : r.service_date}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
