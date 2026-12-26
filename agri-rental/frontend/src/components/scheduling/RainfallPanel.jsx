import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getRainfall, recordRainfall } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { localToday } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState, StatusBadge } from "../ui";
import { FormGrid, Input } from "../forms";

export default function RainfallPanel() {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [start, setStart] = useState(localToday);
  const [end, setEnd] = useState(localToday);
  const [village, setVillage] = useState("");
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { setRecords(await getRainfall(token, start, end, village)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function save(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setError("");
    const form = new FormData(formElement);
    try {
      await recordRainfall(token, form.get("village"), form.get("day"), { rainfall_mm: Number(form.get("rainfall_mm")), source_note: form.get("source_note") || null });
      formElement.reset();
      await load();
    } catch (requestError) { setError(requestError.message); }
  }

  return (
    <div className="screen-grid screen-grid--two">
      <Card>
        <h2>{t("scheduling.manualRainfall")}</h2>
        <p>{t("scheduling.manualRainfallSub")}</p>
        <form onSubmit={save}>
          <FormGrid>
            <Input label={t("common.village")} name="village" required />
            <Input label={t("common.day")} name="day" type="date" required />
            <Input label={t("scheduling.rainfallMm")} name="rainfall_mm" type="number" min="0" max="2000" step="0.1" required />
            <Input label={t("scheduling.sourceNote")} name="source_note" />
          </FormGrid>
          <Button>{t("scheduling.saveManualRecord")}</Button>
        </form>
      </Card>
      <Card>
        <h2>{t("scheduling.rainfallHistory")}</h2>
        <div className="inline-controls">
          <Input label={t("common.start")} type="date" value={start} onChange={(e) => setStart(e.target.value)} />
          <Input label={t("common.end")} type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
          <Input label={t("common.village")} value={village} onChange={(e) => setVillage(e.target.value)} />
          <Button onClick={load}>{t("common.load")}</Button>
        </div>
        <ErrorBanner message={error} />
        {loading ? <LoadingState /> : records.map((record) => (
          <div className="list-row" key={record.id}>
            <div><strong>{record.village} · {record.day}</strong><p>{record.rainfall_mm} mm</p></div>
            <StatusBadge tone={record.threshold_reached ? "warning" : "neutral"}>{record.threshold_reached ? t("scheduling.thresholdReached") : t("scheduling.belowThreshold")}</StatusBadge>
          </div>
        ))}
      </Card>
    </div>
  );
}
