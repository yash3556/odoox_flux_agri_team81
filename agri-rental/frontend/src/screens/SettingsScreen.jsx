import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createUser, getSettings, listAuditLogs, listOperators, listServiceRates, listUsers, saveServiceRate, updateSettings } from "../api";
import { useAuth } from "../auth/AuthContext";
import { tEnum } from "../i18n/helpers";
import { Button, Card, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function SettingsScreen() {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [settings, setSettings] = useState(null);
  const [rates, setRates] = useState([]);
  const [users, setUsers] = useState([]);
  const [operators, setOperators] = useState([]);
  const [audits, setAudits] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [s, r, u, o, a] = await Promise.all([
        getSettings(token), listServiceRates(token), listUsers(token), listOperators(token), listAuditLogs(token),
      ]);
      setSettings(s); setRates(r); setUsers(u); setOperators(o); setAudits(a);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function saveBiz(event) {
    event.preventDefault(); setError(""); setNotice("");
    const f = new FormData(event.currentTarget);
    try {
      await updateSettings(token, {
        business_name: f.get("business_name"), phone: f.get("phone"),
        address: f.get("address"), gst_number: f.get("gst_number"),
        tax_percent: Number(f.get("tax_percent") || 0),
        rainfall_threshold_mm: Number(f.get("rainfall_threshold_mm") || 100),
        invoice_prefix: f.get("invoice_prefix") || "DAR",
        group_discount_percent: Number(f.get("group_discount_percent") || 0),
      });
      setNotice(t("page.saveSettings")); await load();
    } catch (err) { setError(err.message); }
  }

  async function updateRate(rate, rupees) {
    setError(""); setNotice("");
    try {
      await saveServiceRate(token, rate.rental_type, { ...rate, rate_paise: Math.round(Number(rupees) * 100) });
      setNotice(`${rate.label}`); await load();
    } catch (err) { setError(err.message); }
  }

  async function addUser(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      await createUser(token, {
        name: f.get("name"), phone: f.get("phone"), password: f.get("password"),
        role: f.get("role"), operator_id: f.get("operator_id") || null,
      });
      formEl.reset(); setNotice(t("page.createUserBtn")); await load();
    } catch (err) { setError(err.message); }
  }

  if (loading) return <LoadingState />;

  return (
    <>
      <PageHeader eyebrow={t("screens.settingsEyebrow")} title={t("screens.settingsTitle")} description={t("screens.settingsSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <Card>
        <h2>{t("page.serviceRates")}</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>{t("common.service")}</th><th>{t("page.basis")}</th><th>{t("page.currentRate")}</th><th>{t("page.update")}</th></tr></thead>
            <tbody>
              {rates.map((r) => (
                <tr key={r.rental_type}>
                  <td><strong>{r.label}</strong></td>
                  <td>{tEnum(t, r.rate_basis)}</td>
                  <td>₹{(r.rate_paise / 100).toFixed(2)}</td>
                  <td>
                    <form onSubmit={(e) => { e.preventDefault(); updateRate(r, new FormData(e.currentTarget).get("val")); }} className="inline-controls">
                      <input name="val" type="number" step="1" min="0" defaultValue={(r.rate_paise / 100).toFixed(0)} style={{ width: 100 }} />
                      <Button>{t("common.save")}</Button>
                    </form>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {settings && (
        <Card>
          <h2>{t("page.bizSettings")}</h2>
          <form onSubmit={saveBiz}>
            <FormGrid>
              <Input label={t("page.bizName")} name="business_name" defaultValue={settings.business_name} required />
              <Input label={t("common.phone")} name="phone" defaultValue={settings.phone || ""} />
              <Input label={t("page.address")} name="address" defaultValue={settings.address || ""} />
              <Input label={t("page.gstNo")} name="gst_number" defaultValue={settings.gst_number || ""} />
              <Input label={t("page.taxPct")} name="tax_percent" type="number" step="0.1" min="0" defaultValue={settings.tax_percent} />
              <Input label={t("page.groupDiscountPct")} name="group_discount_percent" type="number" step="0.5" min="0" defaultValue={settings.group_discount_percent} />
              <Input label={t("page.rainfallThreshold")} name="rainfall_threshold_mm" type="number" step="1" min="1" defaultValue={settings.rainfall_threshold_mm} />
              <Input label={t("page.invoicePrefix")} name="invoice_prefix" defaultValue={settings.invoice_prefix} />
            </FormGrid>
            <Button>{t("page.saveSettings")}</Button>
          </form>
        </Card>
      )}

      <div className="screen-grid screen-grid--two">
        <Card>
          <h2>{t("page.createUser")}</h2>
          <form onSubmit={addUser}>
            <FormGrid>
              <Input label={t("page.fullName")} name="name" required />
              <Input label={t("common.phone")} name="phone" required minLength={10} />
              <Input label={t("auth.password")} name="password" type="password" required minLength={6} />
              <Select label={t("page.role")} name="role" options={[["staff", tEnum(t, "staff")], ["owner", tEnum(t, "owner")], ["operator", tEnum(t, "operator")], ["admin", tEnum(t, "admin")]]} />
              <Select label={t("page.linkedOp")} name="operator_id" options={[["", t("common.none")], ...operators.map((o) => [o.id, `${o.employee_code} · ${o.name}`])]} />
            </FormGrid>
            <Button>{t("page.createUserBtn")}</Button>
          </form>
        </Card>
        <Card>
          <h2>{t("page.accountsCount", { count: users.length })}</h2>
          {users.map((u) => (
            <div className="list-row" key={u.id}>
              <div><strong>{u.name}</strong><p>{u.phone}</p></div>
              <StatusBadge tone="success">{u.role}</StatusBadge>
            </div>
          ))}
        </Card>
      </div>

      <Card>
        <h2>{t("page.auditLogsCount", { count: audits.length })}</h2>
        {audits.slice(0, 15).map((a) => (
          <div className="list-row" key={a.id}>
            <div><strong>{a.summary}</strong><p>{a.action} · {a.actor_name} ({tEnum(t, a.actor_role)})</p></div>
            <small>{a.created_at?.slice(0, 16).replace("T", " ")}</small>
          </div>
        ))}
      </Card>
    </>
  );
}
