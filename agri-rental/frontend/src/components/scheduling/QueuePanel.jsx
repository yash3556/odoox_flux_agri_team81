import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { getQueue, overrideQueue } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { tEnum } from "../../i18n/helpers";
import { localToday } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState, StatusBadge } from "../ui";
import { Input } from "../forms";

export default function QueuePanel() {
  const { token, user } = useAuth();
  const { t } = useTranslation();
  const [day, setDay] = useState(localToday);
  const [queue, setQueue] = useState([]);
  const [reason, setReason] = useState("");
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { setQueue(await getQueue(token, day)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function override() {
    setError("");
    try { await overrideQueue(token, selected, reason); setReason(""); setSelected(""); await load(); }
    catch (requestError) { setError(requestError.message); }
  }

  return (
    <Card>
      <div className="card-heading">
        <div><h2>{t("scheduling.fcfsTitle")}</h2><p>{t("scheduling.fcfsSub")}</p></div>
        <div className="inline-controls">
          <Input label={t("scheduling.requestedDate")} type="date" value={day} onChange={(e) => setDay(e.target.value)} />
          <Button onClick={load}>{t("scheduling.loadQueue")}</Button>
        </div>
      </div>
      <ErrorBanner message={error} />
      {loading ? <LoadingState /> : queue.map((entry) => (
        <div className="list-row" key={entry.request.id}>
          <div>
            <strong>#{entry.position} · {entry.request.contact_name || t("common.missing")}</strong>
            <p>{entry.request.rental_type ? tEnum(t, entry.request.rental_type) : t("common.notSet")} · {entry.request.village || t("common.notSet")}</p>
          </div>
          {entry.override_reason ? <StatusBadge tone="warning">{entry.override_reason}</StatusBadge> : <StatusBadge>{tEnum(t, "fcfs")}</StatusBadge>}
        </div>
      ))}
      {user?.role === "admin" && (
        <div className="admin-action">
          <h3>{t("scheduling.adminOverride")}</h3>
          <Input label={t("scheduling.requestId")} value={selected} onChange={(e) => setSelected(e.target.value)} />
          <Input label={t("scheduling.requiredReason")} value={reason} onChange={(e) => setReason(e.target.value)} />
          <Button disabled={!selected || reason.trim().length < 5} onClick={override}>{t("scheduling.applyOverride")}</Button>
        </div>
      )}
    </Card>
  );
}
