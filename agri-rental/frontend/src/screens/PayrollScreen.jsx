import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createPayroll, listAttendance, listOperators, listPayroll, markAttendance } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { localToday } from "../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function PayrollScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [operators, setOperators] = useState([]);
  const [payroll, setPayroll] = useState([]);
  const [attendance, setAttendance] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [o, p, a] = await Promise.all([
        user?.role === "operator" ? Promise.resolve([]) : listOperators(token),
        listPayroll(token), listAttendance(token),
      ]);
      setOperators(o); setPayroll(p); setAttendance(a);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function saveAtt(e) {
    e.preventDefault(); const el = e.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await markAttendance(token, { operator_id: f.get("operator_id"), day: f.get("day"), status: f.get("status"), hours_worked: Number(f.get("hours") || 8) });
      setNotice(t("page.saveAttendance")); await load();
    } catch (err) { setError(err.message); }
  }

  async function saveWage(e) {
    e.preventDefault(); const el = e.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await createPayroll(token, {
        operator_id: f.get("operator_id"), period: f.get("period"),
        days_worked: Number(f.get("days_worked") || 0),
        earned_paise: Math.round(Number(f.get("earned")) * 100),
        advance_paise: Math.round(Number(f.get("advance") || 0) * 100),
        paid_paise: Math.round(Number(f.get("paid") || 0) * 100),
      });
      el.reset(); setNotice(t("page.savePayroll")); await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.payrollEyebrow")} title={t("screens.payrollTitle")} description={t("screens.payrollSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      {canEdit && (
        <div className="screen-grid screen-grid--two">
          <Card>
            <h2>{t("page.markAttendance")}</h2>
            <form onSubmit={saveAtt}>
              <FormGrid>
                <Select label={t("common.operator")} name="operator_id" options={operators.map((o) => [o.id, `${o.employee_code} · ${o.name}`])} />
                <Input label={t("common.date")} name="day" type="date" defaultValue={localToday()} required />
                <Select label={t("common.status")} name="status" options={[["present", tEnum(t, "present")], ["half_day", tEnum(t, "half_day")], ["absent", tEnum(t, "absent")], ["leave", tEnum(t, "leave")]]} />
                <Input label={t("common.hours")} name="hours" type="number" min="0" max="24" defaultValue="8" />
              </FormGrid>
              <Button disabled={operators.length === 0}>{t("page.saveAttendance")}</Button>
            </form>
          </Card>
          <Card>
            <h2>{t("page.addWage")}</h2>
            <form onSubmit={saveWage}>
              <FormGrid>
                <Select label={t("common.operator")} name="operator_id" options={operators.map((o) => [o.id, `${o.employee_code} · ${o.name}`])} />
                <Input label={t("page.periodLabel")} name="period" defaultValue={localToday().slice(0, 7)} required />
                <Input label={t("page.daysWorked")} name="days_worked" type="number" min="0" max="31" defaultValue="26" />
                <Input label={t("page.earnedRupees")} name="earned" type="number" min="0" required />
                <Input label={t("page.advanceRupees")} name="advance" type="number" min="0" defaultValue="0" />
                <Input label={t("page.paidNowRupees")} name="paid" type="number" min="0" defaultValue="0" />
              </FormGrid>
              <Button disabled={operators.length === 0}>{t("page.savePayroll")}</Button>
            </form>
          </Card>
        </div>
      )}

      <Card>
        <h2>{t("page.payrollRecords", { count: payroll.length })}</h2>
        {loading ? <LoadingState /> : payroll.length === 0 ? <EmptyState title={t("page.noPayroll")} description={t("page.noPayrollSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.operator")}</th><th>{t("common.period")}</th><th>{t("common.earned")}</th><th>{t("common.advance")}</th><th>{t("common.paid")}</th><th>{t("common.due")}</th><th>{t("common.status")}</th></tr></thead>
              <tbody>{payroll.map((p) => (
                <tr key={p.id}>
                  <td><strong>{p.operator_name || p.operator_id.slice(0, 8)}</strong></td><td>{p.period}</td>
                  <td>{fmt(p.earned_paise)}</td><td>{fmt(p.advance_paise)}</td><td>{fmt(p.paid_paise)}</td>
                  <td><strong>{fmt(p.outstanding_paise)}</strong></td>
                  <td><StatusBadge tone={p.outstanding_paise === 0 ? "success" : "warning"}>{p.status}</StatusBadge></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>

      <Card>
        <h2>{t("page.recentAttendance", { count: attendance.length })}</h2>
        <div className="table-wrap">
          <table><thead><tr><th>{t("common.day")}</th><th>{t("common.status")}</th><th>{t("common.hours")}</th></tr></thead>
            <tbody>{attendance.slice(0, 20).map((a) => (
              <tr key={a.id}><td>{a.day}</td><td><StatusBadge tone={a.status === "present" ? "success" : "neutral"}>{a.status}</StatusBadge></td><td>{a.hours_worked}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
