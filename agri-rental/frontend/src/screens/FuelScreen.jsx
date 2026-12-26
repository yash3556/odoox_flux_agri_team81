import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getFuelRefills, listMachines, recordFuelRefill } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { toKolkataIso } from "../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function FuelScreen() {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language, decimals: 2 });
  const [refills, setRefills] = useState([]);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [r, m] = await Promise.all([getFuelRefills(token), listMachines(token)]);
      setRefills(r); setMachines(m);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  const machineMap = Object.fromEntries(machines.map((m) => [m.id, `${m.code} · ${m.name}`]));
  const totalLiters = refills.reduce((s, r) => s + Number(r.liters || 0), 0);
  const totalCost = refills.reduce((s, r) => s + Number(r.cost_paise || 0), 0);

  async function save(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setError(""); setNotice(""); const f = new FormData(formEl);
    try {
      await recordFuelRefill(token, {
        machine_id: f.get("machine_id"), liters: Number(f.get("liters")),
        cost_paise: Math.round(Number(f.get("cost")) * 100),
        hour_meter: f.get("hour_meter") ? Number(f.get("hour_meter")) : null,
        refilled_at: f.get("refilled_at") ? toKolkataIso(f.get("refilled_at")) : null,
        source_note: f.get("source_note") || null,
      });
      formEl.reset(); setNotice(t("page.saveRefill")); await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.fuelEyebrow")} title={t("screens.fuelTitle")} description={t("screens.fuelSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}
      <div className="summary-grid">
        <Card><small>{t("page.totalRefills")}</small><strong>{refills.length}</strong></Card>
        <Card><small>{t("page.totalLitres")}</small><strong>{totalLiters.toFixed(1)} L</strong></Card>
        <Card><small>{t("page.totalFuelCost")}</small><strong>{fmt(totalCost)}</strong></Card>
      </div>
      <Card>
        <h2>{t("page.logFuelRefill")}</h2>
        <form onSubmit={save}>
          <FormGrid>
            <Select label={t("common.machine")} name="machine_id" options={machines.map((m) => [m.id, `${m.code} · ${m.name}`])} />
            <Input label={t("page.litres")} name="liters" type="number" min="0.1" step="0.1" required />
            <Input label={t("page.costRupees")} name="cost" type="number" min="1" step="0.01" required />
            <Input label={t("page.hourMeter")} name="hour_meter" type="number" min="0" step="0.1" />
            <Input label={t("page.dateTime")} name="refilled_at" type="datetime-local" />
            <Input label={t("page.pumpNote")} name="source_note" />
          </FormGrid>
          <Button disabled={machines.length === 0}>{t("page.saveRefill")}</Button>
        </form>
      </Card>
      <Card>
        <h2>{t("page.refillHistory")}</h2>
        {loading ? <LoadingState /> : refills.length === 0 ? <EmptyState title={t("page.noFuel")} description={t("page.noFuelSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.machine")}</th><th>{t("page.litres")}</th><th>{t("common.cost")}</th><th>{t("page.meter")}</th><th>{t("page.note")}</th><th>{t("common.date")}</th></tr></thead>
              <tbody>{refills.map((r) => (
                <tr key={r.id}><td>{machineMap[r.machine_id] || r.machine_id.slice(0, 8)}</td><td>{r.liters} L</td><td>{fmt(r.cost_paise)}</td><td>{r.hour_meter ?? "—"}</td><td>{r.source_note || "—"}</td><td>{r.refilled_at?.slice(0, 10)}</td></tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
