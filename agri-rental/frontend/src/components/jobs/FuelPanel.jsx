import { useEffect, useState } from "react";

import { getFuelRefills, recordFuelRefill } from "../../api";
import { toKolkataIso } from "../../utils/date";
import { Button, ErrorBanner, LoadingState } from "../ui";
import { FormGrid, Input, Select } from "../forms";

export default function FuelPanel({ job, token }) {
  const [history, setHistory] = useState([]);
  const [machineId, setMachineId] = useState(job.machine_ids[0] || "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setHistory(await getFuelRefills(token, { jobId: job.id }));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [token, job.id]);

  async function save(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setError("");
    const form = new FormData(formElement);
    const payload = {
      machine_id: machineId,
      job_id: job.id,
      liters: Number(form.get("liters")),
      cost_paise: Math.round(Number(form.get("cost")) * 100),
      hour_meter: form.get("hour_meter") ? Number(form.get("hour_meter")) : null,
      refilled_at: form.get("refilled_at")
        ? toKolkataIso(form.get("refilled_at"))
        : null,
      source_note: form.get("source_note") || null,
    };
    try {
      await recordFuelRefill(token, payload);
      formElement.reset();
      await load();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <div className="fuel-panel">
      <h3>Diesel refill</h3>
      <p>Backend stores the authenticated staff account as recorded_by. Dedicated operator attribution is unavailable.</p>
      <ErrorBanner message={error} />
      <form onSubmit={save}>
        <FormGrid>
          <Select
            label="Machine"
            value={machineId}
            onChange={(event) => setMachineId(event.target.value)}
            options={job.machine_ids.map((id, index) => [id, `Machine ${index + 1}`])}
          />
          <Input label="Litres" name="liters" type="number" min="0" step="0.1" required />
          <Input label="Cost (₹)" name="cost" type="number" min="0" step="0.01" required />
          <Input label="Hour meter" name="hour_meter" type="number" min="0" step="0.1" />
          <Input label="Refill date/time" name="refilled_at" type="datetime-local" />
          <Input label="Source note" name="source_note" />
        </FormGrid>
        <Button>Save refill</Button>
      </form>

      <h3>Refill history</h3>
      {loading ? <LoadingState /> : history.length === 0 ? (
        <p>No refill records returned for this job.</p>
      ) : history.map((refill) => (
        <div className="list-row" key={refill.id}>
          <div>
            <strong>{refill.liters} L · ₹{(refill.cost_paise / 100).toFixed(2)}</strong>
            <p>{refill.refilled_at} · recorded by {refill.recorded_by}</p>
          </div>
          {refill.hour_meter != null && <span>Meter {refill.hour_meter}</span>}
        </div>
      ))}
    </div>
  );
}
