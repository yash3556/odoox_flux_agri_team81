import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createSubsidyApplication, createSubsidyScheme, listMachines, listSubsidyApplications, listSubsidySchemes, updateSubsidyApplication } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function SubsidiesScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [schemes, setSchemes] = useState([]);
  const [apps, setApps] = useState([]);
  const [summary, setSummary] = useState(null);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [s, a, m] = await Promise.all([listSubsidySchemes(token), listSubsidyApplications(token), listMachines(token)]);
      setSchemes(s); setApps(a.items || []); setSummary(a.summary); setMachines(m);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function addScheme(e) {
    e.preventDefault(); const el = e.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await createSubsidyScheme(token, {
        code: f.get("code"), name: f.get("name"), category: f.get("category"), department: f.get("department"),
        subsidy_type: "percentage", subsidy_percent: Number(f.get("percent")),
        max_amount_paise: f.get("max_amt") ? Math.round(Number(f.get("max_amt")) * 100) : null,
      });
      el.reset(); setNotice(t("page.addScheme")); await load();
    } catch (err) { setError(err.message); }
  }

  async function addApp(e) {
    e.preventDefault(); const el = e.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await createSubsidyApplication(token, {
        scheme_id: f.get("scheme_id"), reference_number: f.get("reference_number"),
        beneficiary_type: f.get("beneficiary_type"), beneficiary_name: f.get("beneficiary_name"),
        machine_id: f.get("machine_id") || null,
        purchase_cost_paise: Math.round(Number(f.get("purchase_cost")) * 100),
      });
      el.reset(); setNotice(t("page.createApplication")); await load();
    } catch (err) { setError(err.message); }
  }

  async function advance(app, status) {
    setError(""); setNotice("");
    try {
      const payload = { status };
      if (status === "approved") payload.approved_amount_paise = Number(window.prompt(t("common.approved") + " (₹):", String(app.claimed_amount_paise / 100)) || 0) * 100;
      if (status === "amount_received") payload.received_amount_paise = Number(window.prompt(t("common.received") + " (₹):", String((app.approved_amount_paise || app.claimed_amount_paise) / 100)) || 0) * 100;
      await updateSubsidyApplication(token, app.id, payload);
      setNotice(tEnum(t, status)); await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.subsidiesEyebrow")} title={t("screens.subsidiesTitle")} description={t("screens.subsidiesSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <div className="summary-grid">
        <Card><small>{t("page.appliedClaimed")}</small><strong>{fmt(summary?.total_applied_paise)}</strong></Card>
        <Card><small>{t("common.approved")}</small><strong>{fmt(summary?.total_approved_paise)}</strong></Card>
        <Card><small>{t("page.cashReceived")}</small><strong>{fmt(summary?.total_received_paise)}</strong></Card>
        <Card><small>{t("page.pendingSettlement")}</small><strong>{fmt(summary?.total_pending_paise)}</strong></Card>
      </div>

      {canEdit && (
        <div className="screen-grid screen-grid--two">
          <Card>
            <h2>{t("page.newScheme")}</h2>
            <form onSubmit={addScheme}>
              <FormGrid>
                <Input label={t("common.code")} name="code" required />
                <Input label={t("page.schemeName")} name="name" required />
                <Input label={t("page.department")} name="department" defaultValue="MP Agriculture Dept" />
                <Input label={t("common.category")} name="category" defaultValue="Machinery" />
                <Input label={t("page.subsidyPct")} name="percent" type="number" min="0" max="100" step="0.5" defaultValue="40" required />
                <Input label={t("page.maxLimit")} name="max_amt" type="number" min="0" />
              </FormGrid>
              <Button>{t("page.addScheme")}</Button>
            </form>
          </Card>
          <Card>
            <h2>{t("page.newApplication")}</h2>
            <form onSubmit={addApp}>
              <FormGrid>
                <Select label={t("page.scheme")} name="scheme_id" options={schemes.map((s) => [s.id, `${s.name} (${s.subsidy_percent}%)`])} />
                <Input label={t("page.refNo")} name="reference_number" required />
                <Select label={t("page.beneficiaryType")} name="beneficiary_type" options={[["business", tEnum(t, "business")], ["farmer", tEnum(t, "farmer")]]} />
                <Input label={t("page.beneficiaryName")} name="beneficiary_name" defaultValue="Dharti Agri Rentals" required />
                <Select label={t("page.machineOptional")} name="machine_id" options={[["", t("common.none")], ...machines.map((m) => [m.id, `${m.code} · ${m.name}`])]} />
                <Input label={t("page.purchaseCost")} name="purchase_cost" type="number" min="1" required />
              </FormGrid>
              <Button disabled={schemes.length === 0}>{t("page.createApplication")}</Button>
            </form>
          </Card>
        </div>
      )}

      <Card>
        <h2>{t("page.applicationsCount", { count: apps.length })}</h2>
        {loading ? <LoadingState /> : apps.length === 0 ? <EmptyState title={t("page.noApplications")} description={t("page.noApplicationsSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("page.refNo")}</th><th>{t("page.scheme")}</th><th>{t("common.claimed")}</th><th>{t("common.approved")}</th><th>{t("common.received")}</th><th>{t("common.pending")}</th><th>{t("common.status")}</th><th>{t("common.action")}</th></tr></thead>
              <tbody>{apps.map((a) => (
                <tr key={a.id}>
                  <td><strong>{a.reference_number}</strong></td><td>{a.scheme_name}</td>
                  <td>{fmt(a.claimed_amount_paise)}</td><td>{fmt(a.approved_amount_paise)}</td>
                  <td>{fmt(a.received_amount_paise)}</td><td>{fmt(a.pending_amount_paise)}</td>
                  <td><StatusBadge tone={a.status === "amount_received" ? "success" : "warning"}>{a.status}</StatusBadge></td>
                  <td>
                    {canEdit && a.status === "draft" && <button className="link-button" onClick={() => advance(a, "submitted")}>{t("common.submit")}</button>}
                    {canEdit && a.status === "submitted" && <button className="link-button" onClick={() => advance(a, "approved")}>{t("common.approve")}</button>}
                    {canEdit && a.status === "approved" && <button className="link-button" onClick={() => advance(a, "amount_received")}>{t("page.recordReceipt")}</button>}
                  </td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
