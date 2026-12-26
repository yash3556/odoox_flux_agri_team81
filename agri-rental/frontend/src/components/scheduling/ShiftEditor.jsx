import { useState } from "react";
import { useTranslation } from "react-i18next";

import { setOperatorShifts } from "../../api";
import { Button } from "../ui";

const WEEKDAYS_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const WEEKDAYS_HI = ["सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"];

function toRows(shifts) {
  return [0, 1, 2, 3, 4, 5, 6].map((weekday) => {
    const match = (shifts || []).find((s) => s.weekday === weekday);
    return {
      weekday,
      enabled: Boolean(match),
      starts_at: match ? String(match.starts_at).slice(0, 5) : "06:00",
      ends_at: match ? String(match.ends_at).slice(0, 5) : "20:00",
    };
  });
}

export default function ShiftEditor({ token, operatorId, shifts, onSaved, onError }) {
  const { t, i18n } = useTranslation();
  const days = i18n.language === "hi" ? WEEKDAYS_HI : WEEKDAYS_EN;
  const [rows, setRows] = useState(() => toRows(shifts));
  const [busy, setBusy] = useState(false);

  function updateRow(idx, patch) {
    setRows((curr) => curr.map((r, i) => (i === idx ? { ...r, ...patch } : r)));
  }

  async function save(e) {
    e.preventDefault();
    const payload = rows
      .filter((r) => r.enabled)
      .map((r) => ({ weekday: r.weekday, starts_at: r.starts_at, ends_at: r.ends_at }));
    for (const s of payload) {
      if (s.starts_at >= s.ends_at) {
        onError(t("validation.shiftEndAfterStart", { day: days[s.weekday] }));
        return;
      }
    }
    setBusy(true); onError("");
    try { await setOperatorShifts(token, operatorId, payload); await onSaved(); }
    catch (err) { onError(err.message); }
    finally { setBusy(false); }
  }

  return (
    <form onSubmit={save} style={{ display: "grid", gap: 8 }}>
      {rows.map((r, idx) => (
        <div key={r.weekday} style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <label style={{ display: "inline-flex", gap: 6, alignItems: "center", width: 72 }}>
            <input type="checkbox" checked={r.enabled} onChange={(e) => updateRow(idx, { enabled: e.target.checked })} />
            <strong>{days[r.weekday]}</strong>
          </label>
          {r.enabled ? (
            <>
              <input type="time" aria-label={t("subpanels.shiftStart", { day: days[r.weekday] })} value={r.starts_at} onChange={(e) => updateRow(idx, { starts_at: e.target.value })} required />
              <span>–</span>
              <input type="time" aria-label={t("subpanels.shiftEnd", { day: days[r.weekday] })} value={r.ends_at} onChange={(e) => updateRow(idx, { ends_at: e.target.value })} required />
            </>
          ) : (
            <span className="hint">{t("subpanels.dayOff")}</span>
          )}
        </div>
      ))}
      <div style={{ marginTop: 6 }}>
        <Button disabled={busy}>{busy ? t("common.saving") : t("subpanels.saveWeeklyShifts")}</Button>
      </div>
    </form>
  );
}
