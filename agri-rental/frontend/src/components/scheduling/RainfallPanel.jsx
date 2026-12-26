import { useEffect, useState } from "react";

import { getRainfall, recordRainfall } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { localToday } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState, StatusBadge } from "../ui";
import { FormGrid, Input } from "../forms";

export default function RainfallPanel() {
  const { token } = useAuth();
  const [start, setStart] = useState(localToday);
  const [end, setEnd] = useState(localToday);
  const [village, setVillage] = useState("");
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setRecords(await getRainfall(token, start, end, village));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [token]);

  async function save(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setError("");
    const form = new FormData(formElement);
    try {
      await recordRainfall(token, form.get("village"), form.get("day"), {
        rainfall_mm: Number(form.get("rainfall_mm")),
        source_note: form.get("source_note") || null,
      });
      formElement.reset();
      await load();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <div className="screen-grid screen-grid--two">
      <Card>
        <h2>Manual rainfall record</h2>
        <p>Current backend uses a fixed 100 mm threshold. No forecast provider is integrated.</p>
        <form onSubmit={save}>
          <FormGrid>
            <Input label="Village" name="village" required />
            <Input label="Day" name="day" type="date" required />
            <Input label="Rainfall (mm)" name="rainfall_mm" type="number" min="0" max="2000" step="0.1" required />
            <Input label="Source note" name="source_note" />
          </FormGrid>
          <Button>Save manual record</Button>
        </form>
      </Card>

      <Card>
        <h2>Rainfall history</h2>
        <div className="inline-controls">
          <Input label="Start" type="date" value={start} onChange={(event) => setStart(event.target.value)} />
          <Input label="End" type="date" value={end} onChange={(event) => setEnd(event.target.value)} />
          <Input label="Village" value={village} onChange={(event) => setVillage(event.target.value)} />
          <Button onClick={load}>Load</Button>
        </div>
        <ErrorBanner message={error} />
        {loading ? <LoadingState /> : records.map((record) => (
          <div className="list-row" key={record.id}>
            <div><strong>{record.village} · {record.day}</strong><p>{record.rainfall_mm} mm · manually entered</p></div>
            <StatusBadge tone={record.threshold_reached ? "warning" : "neutral"}>
              {record.threshold_reached ? "100 mm reached" : "Below 100 mm"}
            </StatusBadge>
          </div>
        ))}
      </Card>
    </div>
  );
}
