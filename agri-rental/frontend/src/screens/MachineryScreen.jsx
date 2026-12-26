import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createMachine, deactivateMachine, getMachineDetail, listMachines, listOperators, updateMachine } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

const statusTone = (s) => (s === "available" ? "success" : s === "breakdown" ? "warning" : "neutral");

export default function MachineryScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [machines, setMachines] = useState([]);
  const [operators, setOperators] = useState([]);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [m, o] = await Promise.all([listMachines(token), listOperators(token)]);
      setMachines(m); setOperators(o);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function add(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      await createMachine(token, {
        code: f.get("code"), name: f.get("name"), machine_type: f.get("machine_type"),
        manufacturer: f.get("manufacturer") || null, model: f.get("model") || null,
        registration_number: f.get("registration_number") || null,
        purchase_date: f.get("purchase_date") || null,
        purchase_cost_paise: f.get("purchase_cost") ? Math.round(Number(f.get("purchase_cost")) * 100) : 0,
        current_meter_hours: Number(f.get("meter_hours") || 0),
        service_interval_hours: Number(f.get("service_interval") || 250),
        assigned_operator_id: f.get("assigned_operator_id") || null,
      });
      formEl.reset(); setNotice(t("page.registerMachine")); await load();
    } catch (err) { setError(err.message); }
  }

  async function changeStatus(id, status) {
    setError(""); setNotice("");
    try {
      if (status === "inactive") await deactivateMachine(token, id);
      else await updateMachine(token, id, { availability_status: status, is_active: true });
      setNotice(tEnum(t, status)); await load();
      if (detail?.machine?.id === id) setDetail(await getMachineDetail(token, id));
    } catch (err) { setError(err.message); }
  }

  async function openDetail(id) {
    setError("");
    try { setDetail(await getMachineDetail(token, id)); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.machineryEyebrow")} title={t("screens.machineryTitle")} description={t("screens.machinerySub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      {canEdit && (
        <Card>
          <h2>{t("page.addMachine")}</h2>
          <form onSubmit={add}>
            <FormGrid>
              <Input label={t("page.machineCode")} name="code" placeholder="TR-09" required />
              <Input label={t("common.name")} name="name" required />
              <Select label={t("common.category")} name="machine_type" options={[["tractor", tEnum(t, "tractor")], ["seed_drill", tEnum(t, "seed_drill")], ["combine_harvester", tEnum(t, "combine_harvester")], ["straw_reaper", tEnum(t, "straw_reaper")], ["small_tool", tEnum(t, "small_tool")]]} />
              <Input label={t("page.manufacturer")} name="manufacturer" />
              <Input label={t("page.model")} name="model" />
              <Input label={t("page.regNo")} name="registration_number" />
              <Input label={t("page.purchaseDate")} name="purchase_date" type="date" />
              <Input label={t("page.purchaseCost")} name="purchase_cost" type="number" min="0" />
              <Input label={t("page.meterHours")} name="meter_hours" type="number" min="0" step="0.1" defaultValue="0" />
              <Input label={t("page.serviceInterval")} name="service_interval" type="number" min="10" defaultValue="250" />
              <Select label={t("page.assignedOperator")} name="assigned_operator_id" options={[["", t("common.unassigned")], ...operators.map((o) => [o.id, `${o.employee_code} · ${o.name}`])]} />
            </FormGrid>
            <Button>{t("page.registerMachine")}</Button>
          </form>
        </Card>
      )}

      <Card>
        <h2>{t("page.fleetInventory", { count: machines.length })}</h2>
        {loading ? <LoadingState /> : machines.length === 0 ? <EmptyState title={t("page.noMachinery")} description={t("page.noMachinerySub")} /> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>{t("common.code")}</th><th>{t("common.name")}</th><th>{t("common.type")}</th><th>{t("common.hours")}</th><th>{t("page.nextService")}</th><th>{t("common.status")}</th><th>{t("common.actions")}</th></tr></thead>
              <tbody>
                {machines.map((m) => (
                  <tr key={m.id}>
                    <td><strong>{m.code}</strong></td>
                    <td>{m.name}</td>
                    <td>{tEnum(t, m.machine_type)}</td>
                    <td>{m.current_meter_hours ?? 0} hrs</td>
                    <td>{m.next_service_due_hours ?? "—"} hrs</td>
                    <td><StatusBadge tone={statusTone(m.availability_status)}>{m.availability_status}</StatusBadge></td>
                    <td>
                      <button className="link-button" onClick={() => openDetail(m.id)}>{t("common.details")}</button>
                      {canEdit && m.is_active && (
                        <> {" · "}
                          <select aria-label={m.code} value={m.availability_status} onChange={(e) => changeStatus(m.id, e.target.value)}>
                            <option value="available">{tEnum(t, "available")}</option>
                            <option value="booked">{tEnum(t, "booked")}</option>
                            <option value="working">{tEnum(t, "working")}</option>
                            <option value="maintenance">{tEnum(t, "maintenance")}</option>
                            <option value="breakdown">{tEnum(t, "breakdown")}</option>
                            <option value="inactive">{t("page.deactivate")}</option>
                          </select>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {detail && (
        <Card>
          <div className="card-heading">
            <div><h2>{detail.machine.code} — {detail.machine.name}</h2><p>{detail.machine.manufacturer || ""} {detail.machine.model || ""} · {detail.machine.registration_number || "—"}</p></div>
            <button className="link-button" onClick={() => setDetail(null)}>{t("common.close")}</button>
          </div>
          <div className="summary-grid">
            <Card><small>{t("page.jobsDone")}</small><strong>{detail.summary.total_jobs} ({detail.summary.completed_jobs})</strong></Card>
            <Card><small>{t("common.revenue")}</small><strong>{fmt(detail.summary.total_revenue_paise)}</strong></Card>
            <Card><small>{t("page.fuelCostL", { l: detail.summary.total_fuel_liters })}</small><strong>{fmt(detail.summary.total_fuel_cost_paise)}</strong></Card>
            <Card><small>{t("page.maintenanceCost")}</small><strong>{fmt(detail.summary.total_maintenance_cost_paise)}</strong></Card>
            <Card><small>{t("page.netContribution")}</small><strong>{fmt(detail.summary.net_contribution_paise)}</strong></Card>
            <Card><small>{t("nav.incidents")}</small><strong>{detail.summary.total_incidents}</strong></Card>
          </div>
        </Card>
      )}
    </>
  );
}
