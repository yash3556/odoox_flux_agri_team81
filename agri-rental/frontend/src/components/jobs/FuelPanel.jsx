import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getFuelRefills, listMachines, recordFuelRefill } from "../../api";
import { formatMoney } from "../../i18n/format";
import { toKolkataIso } from "../../utils/date";
import { Button, ErrorBanner, LoadingState } from "../ui";
import { FormGrid, Input, Select } from "../forms";

export default function FuelPanel({ job, token }) {
  const { t, i18n } = useTranslation();
  const [history, setHistory] = useState([]);
  const [machines, setMachines] = useState([]);
  const [machineId, setMachineId] = useState(job.machine_ids[0] || "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [refills, allMachines] = await Promise.all([
        getFuelRefills(token, { jobId: job.id }),
        listMachines(token),
      ]);
      setHistory(refills);
      setMachines(allMachines);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token, job.id]);

  const labelFor = (id) => {
    const found = machines.find((m) => m.id === id);
    return found ? `${found.code} · ${found.name}` : id.slice(0, 8);
  };

  async function save(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setError("");
    const form = new FormData(formElement);
    try {
      await recordFuelRefill(token, {
        machine_id: machineId, job_id: job.id,
        liters: Number(form.get("liters")),
        cost_paise: Math.round(Number(form.get("cost")) * 100),
        hour_meter: form.get("hour_meter") ? Number(form.get("hour_meter")) : null,
        refilled_at: form.get("refilled_at") ? toKolkataIso(form.get("refilled_at")) : null,
        source_note: form.get("source_note") || null,
      });
      formElement.reset();
      await load();
    } catch (requestError) { setError(requestError.message); }
  }

  return (
    <div className="fuel-panel">
      <h3>{t("subpanels.dieselRefill")}</h3>
      <ErrorBanner message={error} />
      <form onSubmit={save}>
        <FormGrid>
          <Select label={t("common.machine")} value={machineId} onChange={(e) => setMachineId(e.target.value)} options={job.machine_ids.map((id) => [id, labelFor(id)])} />
          <Input label={t("page.litres")} name="liters" type="number" min="0.1" step="0.1" required />
          <Input label={t("page.costRupees")} name="cost" type="number" min="1" step="0.01" required />
          <Input label={t("page.hourMeter")} name="hour_meter" type="number" min="0" step="0.1" />
          <Input label={t("subpanels.refillDateTime")} name="refilled_at" type="datetime-local" />
          <Input label={t("subpanels.sourceNote")} name="source_note" />
        </FormGrid>
        <Button>{t("page.saveRefill")}</Button>
      </form>

      <h3>{t("page.refillHistory")}</h3>
      {loading ? <LoadingState /> : history.length === 0 ? (
        <p>{t("subpanels.noRefillRecords")}</p>
      ) : history.map((refill) => (
        <div className="list-row" key={refill.id}>
          <div>
            <strong>{refill.liters} L · {formatMoney(refill.cost_paise, { lang: i18n.language, decimals: 2 })}</strong>
            <p>{labelFor(refill.machine_id)} · {refill.refilled_at?.slice(0, 10)}</p>
          </div>
          {refill.hour_meter != null && <span>{t("page.meter")} {refill.hour_meter}</span>}
        </div>
      ))}
    </div>
  );
}
