import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { addOperatorLeave, createOperator, getOperatorDetail, listMachines, listOperators, setOperatorShifts } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { toKolkataIso } from "../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function OperatorsScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [operators, setOperators] = useState([]);
  const [machines, setMachines] = useState([]);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [o, m] = await Promise.all([listOperators(token), listMachines(token)]);
      setOperators(o); setMachines(m);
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
      const op = await createOperator(token, {
        employee_code: f.get("employee_code"), name: f.get("name"), phone: f.get("phone") || null,
        employment_type: f.get("employment_type"), wage_type: f.get("wage_type"),
        wage_rate_paise: f.get("wage_rate") ? Math.round(Number(f.get("wage_rate")) * 100) : 0,
        assigned_machine_id: f.get("assigned_machine_id") || null,
      });
      await setOperatorShifts(token, op.id, [0,1,2,3,4,5,6].map((d) => ({ weekday: d, starts_at: "06:00", ends_at: "20:00" })));
      formEl.reset(); setNotice(t("page.registerOperator")); await load();
    } catch (err) { setError(err.message); }
  }

  async function addLeave(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      await addOperatorLeave(token, detail.operator.id, {
        starts_at: toKolkataIso(f.get("starts_at")),
        ends_at: toKolkataIso(f.get("ends_at")),
        reason: f.get("reason") || null,
      });
      formEl.reset(); setNotice(t("scheduling.saveLeave"));
      setDetail(await getOperatorDetail(token, detail.operator.id));
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.operatorsEyebrow")} title={t("screens.operatorsTitle")} description={t("screens.operatorsSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      {canEdit && (
        <Card>
          <h2>{t("page.registerOperator")}</h2>
          <form onSubmit={add}>
            <FormGrid>
              <Input label={t("page.empCode")} name="employee_code" placeholder="OP-11" required />
              <Input label={t("page.fullName")} name="name" required />
              <Input label={t("common.phone")} name="phone" />
              <Select label={t("page.employment")} name="employment_type" options={[["permanent", tEnum(t, "permanent")], ["seasonal", tEnum(t, "seasonal")], ["contract", tEnum(t, "contract")]]} />
              <Select label={t("page.wageType")} name="wage_type" options={[["monthly", tEnum(t, "monthly")], ["daily", tEnum(t, "daily")], ["per_hour", tEnum(t, "per_hour")]]} />
              <Input label={t("page.wageRate")} name="wage_rate" type="number" min="0" />
              <Select label={t("page.assignedMachine")} name="assigned_machine_id" options={[["", t("common.unassigned")], ...machines.map((m) => [m.id, `${m.code} · ${m.name}`])]} />
            </FormGrid>
            <Button>{t("page.registerOperator")}</Button>
          </form>
        </Card>
      )}

      <Card>
        <h2>{t("nav.operators")} ({operators.length})</h2>
        {loading ? <LoadingState /> : operators.length === 0 ? <EmptyState title={t("page.noOperators")} description={t("page.noOperatorsSub")} /> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>{t("common.code")}</th><th>{t("common.name")}</th><th>{t("common.phone")}</th><th>{t("common.type")}</th><th>{t("nav.payroll")}</th><th>{t("common.status")}</th><th></th></tr></thead>
              <tbody>
                {operators.map((op) => (
                  <tr key={op.id}>
                    <td><strong>{op.employee_code}</strong></td>
                    <td>{op.name}</td>
                    <td>{op.phone || "—"}</td>
                    <td>{tEnum(t, op.employment_type)}</td>
                    <td>{fmt(op.wage_rate_paise)} / {tEnum(t, op.wage_type)}</td>
                    <td><StatusBadge tone={op.is_active ? "success" : "warning"}>{op.is_active ? "active" : "inactive"}</StatusBadge></td>
                    <td><button className="link-button" onClick={async () => setDetail(await getOperatorDetail(token, op.id))}>{t("common.profile")}</button></td>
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
            <div><h2>{detail.operator.employee_code} — {detail.operator.name}</h2><p>{t("scheduling.weeklyShifts", { count: detail.shifts.length })}</p></div>
            <button className="link-button" onClick={() => setDetail(null)}>{t("common.close")}</button>
          </div>
          <div className="summary-grid">
            <Card><small>{t("page.jobsDone")}</small><strong>{detail.summary.total_jobs} ({detail.summary.completed_jobs})</strong></Card>
            <Card><small>{t("page.totalEarned")}</small><strong>{fmt(detail.summary.total_earned_paise)}</strong></Card>
            <Card><small>{t("page.totalPaid")}</small><strong>{fmt(detail.summary.total_paid_paise)}</strong></Card>
            <Card><small>{t("page.outstandingWages")}</small><strong>{fmt(detail.summary.outstanding_wage_paise)}</strong></Card>
          </div>
          {canEdit && (
            <form onSubmit={addLeave} style={{ marginTop: 16 }}>
              <h3>{t("page.recordLeave")}</h3>
              <FormGrid>
                <Input label={t("common.startsAt")} name="starts_at" type="datetime-local" required />
                <Input label={t("common.endsAt")} name="ends_at" type="datetime-local" required />
                <Input label={t("common.reason")} name="reason" />
              </FormGrid>
              <Button>{t("scheduling.saveLeave")}</Button>
            </form>
          )}
        </Card>
      )}
    </>
  );
}
