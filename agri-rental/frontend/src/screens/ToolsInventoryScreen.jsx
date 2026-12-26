import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { checkoutTool, createTool, listFarmers, listToolCheckouts, listTools, returnTool } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function ToolsInventoryScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [tools, setTools] = useState([]);
  const [checkouts, setCheckouts] = useState([]);
  const [farmers, setFarmers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [tl, c, f] = await Promise.all([listTools(token), listToolCheckouts(token), listFarmers(token, { pageSize: 200 })]);
      setTools(tl); setCheckouts(c); setFarmers(f.items || []);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function addTool(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setError(""); setNotice(""); const f = new FormData(formEl);
    try {
      await createTool(token, {
        code: f.get("code"), name: f.get("name"), category: f.get("category"),
        total_quantity: Number(f.get("total_quantity")),
        daily_rate_paise: Math.round(Number(f.get("daily_rate")) * 100),
        deposit_paise: Math.round(Number(f.get("deposit")) * 100),
        overdue_fee_per_day_paise: Math.round(Number(f.get("overdue_fee") || f.get("daily_rate")) * 100),
      });
      formEl.reset(); setNotice(t("page.saveTool")); await load();
    } catch (err) { setError(err.message); }
  }

  async function checkout(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setError(""); setNotice(""); const f = new FormData(formEl);
    try {
      await checkoutTool(token, { tool_id: f.get("tool_id"), farmer_id: f.get("farmer_id"), quantity: Number(f.get("quantity")), expected_return_date: f.get("expected_return_date"), notes: f.get("notes") || null });
      formEl.reset(); setNotice(t("page.checkout")); await load();
    } catch (err) { setError(err.message); }
  }

  async function handleReturn(c) {
    const deduction = window.prompt(t("subpanels.returnDeductionPrompt", { name: c.tool_name, deposit: fmt(c.deposit_collected_paise) }), "0");
    if (deduction === null) return;
    setError(""); setNotice("");
    try {
      const res = await returnTool(token, c.id, { damage_deduction_paise: Math.round(Number(deduction || 0) * 100) });
      setNotice(`${fmt(res.rental_charge_paise)} · ${fmt(res.deposit_refund_paise)}`);
      await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.toolsEyebrow")} title={t("screens.toolsTitle")} description={t("screens.toolsSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      {canEdit && (
        <div className="screen-grid screen-grid--two">
          <Card>
            <h2>{t("page.addTool")}</h2>
            <form onSubmit={addTool}>
              <FormGrid>
                <Input label={t("common.code")} name="code" required />
                <Input label={t("page.toolName")} name="name" required />
                <Input label={t("common.category")} name="category" defaultValue="sprayer" />
                <Input label={t("page.totalStock")} name="total_quantity" type="number" min="1" required />
                <Input label={t("page.dailyRate")} name="daily_rate" type="number" min="0" defaultValue="300" required />
                <Input label={t("page.deposit")} name="deposit" type="number" min="0" defaultValue="500" required />
              </FormGrid>
              <Button>{t("page.saveTool")}</Button>
            </form>
          </Card>
          <Card>
            <h2>{t("page.checkoutTool")}</h2>
            <form onSubmit={checkout}>
              <FormGrid>
                <Select label={t("page.tool")} name="tool_id" options={tools.map((tl) => [tl.id, `${tl.name} (${tl.available_quantity})`])} />
                <Select label={t("common.farmer")} name="farmer_id" options={farmers.map((f) => [f.id, `${f.name} (${f.village})`])} />
                <Input label={t("common.quantity")} name="quantity" type="number" min="1" defaultValue="1" required />
                <Input label={t("page.expectedReturn")} name="expected_return_date" type="date" required />
              </FormGrid>
              <Button disabled={tools.length === 0 || farmers.length === 0}>{t("page.checkout")}</Button>
            </form>
          </Card>
        </div>
      )}

      <Card>
        <h2>{t("page.toolStock", { count: tools.length })}</h2>
        {loading ? <LoadingState /> : tools.length === 0 ? <EmptyState title={t("page.noTools")} description={t("page.noToolsSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.code")}</th><th>{t("common.name")}</th><th>{t("common.total")}</th><th>{t("common.available")}</th><th>{t("page.rented")}</th><th>{t("page.dailyRate")}</th><th>{t("page.deposit")}</th></tr></thead>
              <tbody>{tools.map((tl) => <tr key={tl.id}><td><strong>{tl.code}</strong></td><td>{tl.name}</td><td>{tl.total_quantity}</td><td>{tl.available_quantity}</td><td>{tl.rented_quantity}</td><td>{fmt(tl.daily_rate_paise)}</td><td>{fmt(tl.deposit_paise)}</td></tr>)}</tbody>
            </table>
          </div>
        )}
      </Card>

      <Card>
        <h2>{t("page.checkoutsReturns", { count: checkouts.length })}</h2>
        <div className="table-wrap">
          <table><thead><tr><th>{t("page.tool")}</th><th>{t("common.farmer")}</th><th>{t("common.qty")}</th><th>{t("page.expectedReturn")}</th><th>{t("page.deposit")}</th><th>{t("common.status")}</th><th>{t("common.action")}</th></tr></thead>
            <tbody>{checkouts.map((c) => (
              <tr key={c.id}>
                <td>{c.tool_name}</td><td>{c.farmer_name}</td><td>{c.quantity}</td><td>{c.expected_return_date}</td>
                <td>{fmt(c.deposit_collected_paise)}</td>
                <td><StatusBadge tone={c.status === "returned" ? "success" : "warning"}>{c.status}</StatusBadge></td>
                <td>{canEdit && c.status === "out" ? <button className="link-button" onClick={() => handleReturn(c)}>{t("page.returnSettle")}</button> : c.deposit_refund_paise != null ? fmt(c.deposit_refund_paise) : "—"}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
