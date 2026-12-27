import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getReservations } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { tEnum } from "../../i18n/helpers";
import { formatDateTime } from "../../i18n/format";
import { Button, Card, EmptyState, ErrorBanner, LoadingState } from "../ui";
import { Input } from "../forms";
import RescheduleForm from "./RescheduleForm";
import SmartReservationForm from "./SmartReservationForm";

export default function ReservationPanel() {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const [day, setDay] = useState("");
  const [reservations, setReservations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  async function load() {
    setLoading(true); setError("");
    try {
      setReservations(await getReservations(token, day));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [token, day]);

  function handleCreated() {
    setRefreshKey((k) => k + 1);
    load();
  }

  return (
    <>
      <Card>
        <h2>{t("scheduling.createReservation")}</h2>
        <SmartReservationForm token={token} onCreated={handleCreated} refreshKey={refreshKey} />
      </Card>

      <Card>
        <div className="card-heading">
          <div>
            <h2>{t("scheduling.reservationsCount", { count: reservations.length })}</h2>
            <p>{t("scheduling.reservationsSub")}</p>
          </div>
          <div className="inline-controls">
            <Input label={t("scheduling.dayOptional")} type="date" value={day} onChange={(e) => setDay(e.target.value)} />
            {day && <button type="button" className="link-button" onClick={() => setDay("")}>{t("common.all")}</button>}
            <Button onClick={load}>{t("common.refresh")}</Button>
          </div>
        </div>
        <ErrorBanner message={error} />
        {loading ? <LoadingState /> : reservations.length === 0 ? (
          <EmptyState title={t("scheduling.noReservations")} description={t("scheduling.noReservationsSub")} />
        ) : reservations.map((r) => (
          <div className="list-row" key={r.id}>
            <div>
              <strong>{tEnum(t, r.rental_type)} · {r.village}</strong>
              <p>
                {formatDateTime(r.starts_at, i18n.language)} → {formatDateTime(r.ends_at, i18n.language)}
                {" · "}
                {r.has_job ? t("scheduling.jobCreated") : t("scheduling.readyForJob")}
              </p>
            </div>
            <button className="link-button" onClick={() => setSelected(r)}>{t("scheduling.reschedule")}</button>
          </div>
        ))}
      </Card>

      {selected && (
        <Card>
          <h2>{t("scheduling.rescheduleReservation")}</h2>
          <RescheduleForm reservation={selected} onSaved={() => { setSelected(null); handleCreated(); }} />
        </Card>
      )}
    </>
  );
}
