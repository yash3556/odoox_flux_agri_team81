import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { listTravelTimes, setTravelTime } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { Button, Card, EmptyState, ErrorBanner, LoadingState } from "../ui";
import { FormGrid, Input } from "../forms";

export default function TravelPanel() {
  const { token, user } = useAuth();
  const { t } = useTranslation();
  const [times, setTimes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { setTimes(await listTravelTimes(token)); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function save(e) {
    e.preventDefault(); const el = e.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await setTravelTime(token, f.get("from_village"), f.get("to_village"), Number(f.get("minutes")));
      el.reset(); setNotice(t("scheduling.saveTravel")); await load();
    } catch (err) { setError(err.message); }
  }

  return (
    <Card>
      <h2>{t("scheduling.travelTitle")}</h2>
      <p>{t("scheduling.travelSub")}</p>
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}
      {user?.role === "admin" && (
        <form onSubmit={save} style={{ marginBottom: 16 }}>
          <FormGrid>
            <Input label={t("scheduling.fromVillage")} name="from_village" required />
            <Input label={t("scheduling.toVillage")} name="to_village" required />
            <Input label={t("scheduling.travelMinutes")} name="minutes" type="number" min="1" max="1440" required />
          </FormGrid>
          <Button>{t("scheduling.saveTravel")}</Button>
        </form>
      )}
      {loading ? <LoadingState /> : times.length === 0 ? (
        <EmptyState title={t("scheduling.noTravel")} description={t("scheduling.noTravelSub")} />
      ) : times.map((item) => (
        <div className="list-row" key={`${item.from_village}-${item.to_village}`}>
          <div><strong>{item.from_village} → {item.to_village}</strong></div>
          <span>{item.travel_minutes} min</span>
        </div>
      ))}
    </Card>
  );
}
