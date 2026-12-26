import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import {
  addOperatorLeave, deleteOperatorLeave, getDayCalendar,
  getOperatorLeave, getOperatorShifts, listOperators, updateOperatorLeave,
} from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { tEnum, tLocaleDate } from "../../i18n/helpers";
import { localToday, toKolkataIso } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState, StatusBadge } from "../ui";
import { FormGrid, Input, Select } from "../forms";
import ShiftEditor from "./ShiftEditor";

const WEEKDAYS_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const WEEKDAYS_HI = ["सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"];

export default function CalendarPanel() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const loc = tLocaleDate(i18n.language);
  const days = i18n.language === "hi" ? WEEKDAYS_HI : WEEKDAYS_EN;
  const [day, setDay] = useState(localToday);
  const [calendar, setCalendar] = useState(null);
  const [operators, setOperators] = useState([]);
  const [operatorId, setOperatorId] = useState("");
  const [shifts, setShifts] = useState([]);
  const [leave, setLeave] = useState([]);
  const [editingLeave, setEditingLeave] = useState(null);
  const [editingShifts, setEditingShifts] = useState(false);
  const [scheduleLoaded, setScheduleLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  const fmtTime = (iso) => new Date(iso).toLocaleTimeString(loc, { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false });
  const fmtDT = (iso) => new Date(iso).toLocaleString(loc, { timeZone: "Asia/Kolkata", day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false });
  const formatWindow = (w) =>
    new Date(w.ends_at).getTime() - new Date(w.starts_at).getTime() >= 23.9 * 3600 * 1000
      ? t("scheduling.allDay")
      : `${fmtTime(w.starts_at)}–${fmtTime(w.ends_at)} IST`;

  async function load() {
    setLoading(true); setError("");
    try {
      const [dayData, operatorData] = await Promise.all([getDayCalendar(token, day), listOperators(token)]);
      setCalendar(dayData); setOperators(operatorData);
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token, day]);

  async function loadOperatorSchedule(id = operatorId) {
    if (!id) return;
    setError("");
    try {
      const [shiftData, leaveData] = await Promise.all([getOperatorShifts(token, id), getOperatorLeave(token, id)]);
      setShifts(shiftData.shifts || []); setLeave(leaveData); setScheduleLoaded(true);
    } catch (requestError) { setError(requestError.message); }
  }

  useEffect(() => {
    setEditingShifts(false);
    if (operatorId) loadOperatorSchedule(operatorId);
    else { setShifts([]); setLeave([]); setScheduleLoaded(false); }
  }, [operatorId]);

  async function saveLeave(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    setError(""); setNotice("");
    const f = new FormData(formEl);
    if (f.get("ends_at") <= f.get("starts_at")) { setError(t("validation.leaveEndAfterStart")); return; }
    try {
      const payload = { starts_at: toKolkataIso(f.get("starts_at")), ends_at: toKolkataIso(f.get("ends_at")), reason: f.get("reason") || null };
      if (editingLeave) { await updateOperatorLeave(token, operatorId, editingLeave.id, payload); setEditingLeave(null); setNotice(t("scheduling.updateLeave")); }
      else { await addOperatorLeave(token, operatorId, payload); setNotice(t("scheduling.saveLeave")); }
      formEl.reset();
      await Promise.all([loadOperatorSchedule(operatorId), load()]);
    } catch (requestError) { setError(requestError.message); }
  }

  async function removeLeave(leaveId) {
    if (!window.confirm(t("common.delete") + "?")) return;
    setError(""); setNotice("");
    try {
      await deleteOperatorLeave(token, operatorId, leaveId);
      setNotice(t("common.delete"));
      await Promise.all([loadOperatorSchedule(operatorId), load()]);
    } catch (requestError) { setError(requestError.message); }
  }

  return (
    <>
      <Card>
        <div className="card-heading">
          <div><h2>{t("scheduling.dayAvailability", { day })}</h2><p>{t("scheduling.dayAvailabilitySub")}</p></div>
          <div className="inline-controls">
            <Input label={t("common.day")} type="date" value={day} onChange={(e) => setDay(e.target.value)} />
            <Button onClick={load}>{t("common.load")}</Button>
          </div>
        </div>
        <ErrorBanner message={error} />
        {notice && <div className="success-banner">{notice}</div>}
        {loading ? <LoadingState /> : calendar && (
          <div className="screen-grid screen-grid--two">
            <div>
              <h3>{t("common.machines")}</h3>
              {calendar.machines.map((m) => (
                <div className="list-row" key={m.id}>
                  <div><strong>{m.code} · {m.name}</strong><p>{m.available_windows.length > 0 ? m.available_windows.map(formatWindow).join(", ") : m.unavailable_reason || tEnum(t, "unavailable")}</p></div>
                  <StatusBadge tone={m.available_windows.length > 0 ? "success" : "warning"}>{m.reservations.length > 0 ? `${m.reservations.length} ${tEnum(t, "booked")}` : m.availability_status}</StatusBadge>
                </div>
              ))}
            </div>
            <div>
              <h3>{t("nav.operators")}</h3>
              {calendar.operators.map((op) => (
                <div className="list-row" key={op.id}>
                  <div><strong>{op.employee_code} · {op.name}</strong><p>{op.available_windows.length > 0 ? op.available_windows.map(formatWindow).join(", ") : op.unavailable_reason || tEnum(t, "unavailable")}</p></div>
                  <StatusBadge tone={op.available_windows.length > 0 ? "success" : "warning"}>{op.reservations.length > 0 ? `${op.reservations.length} ${tEnum(t, "booked")}` : op.available_windows.length > 0 ? "available" : "unavailable"}</StatusBadge>
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>

      <Card>
        <h2>{t("scheduling.shiftsAndLeave")}</h2>
        <div className="inline-controls">
          <Select label={t("common.operator")} value={operatorId} onChange={(e) => setOperatorId(e.target.value)} options={[["", t("scheduling.selectOperator")], ...operators.map((item) => [item.id, `${item.employee_code} · ${item.name}`])]} />
          <Button disabled={!operatorId} onClick={() => loadOperatorSchedule(operatorId)}>{t("scheduling.loadShiftsLeave")}</Button>
        </div>

        {scheduleLoaded && (
          <div className="screen-grid screen-grid--two" style={{ marginTop: 16 }}>
            <div>
              <div className="card-heading">
                <h3>{t("scheduling.weeklyShifts", { count: shifts.length })}</h3>
                {canEdit && <button type="button" className="link-button" onClick={() => setEditingShifts((v) => !v)}>{editingShifts ? t("common.cancel") : t("scheduling.editShifts")}</button>}
              </div>
              {editingShifts ? (
                <ShiftEditor key={`${operatorId}-${shifts.length}`} token={token} operatorId={operatorId} shifts={shifts} onError={setError} onSaved={async () => { setEditingShifts(false); setNotice(t("common.save")); await Promise.all([loadOperatorSchedule(operatorId), load()]); }} />
              ) : shifts.length === 0 ? <p>{t("scheduling.noShifts")}</p> : shifts.map((s, idx) => (
                <div className="list-row" key={`${s.weekday}-${idx}`}><strong>{days[s.weekday] || `${s.weekday}`}</strong><span>{String(s.starts_at).slice(0, 5)} – {String(s.ends_at).slice(0, 5)}</span></div>
              ))}
            </div>
            <div>
              <h3>{t("scheduling.leaveRecords", { count: leave.length })}</h3>
              {leave.length === 0 ? <p>{t("scheduling.noLeave")}</p> : leave.map((item) => (
                <div className="list-row" key={item.id}>
                  <div><strong>{item.reason || tEnum(t, "leave")}</strong><p>{fmtDT(item.starts_at)} → {fmtDT(item.ends_at)} IST</p></div>
                  {canEdit && <span style={{ display: "inline-flex", gap: 8 }}><button type="button" className="link-button" onClick={() => setEditingLeave(item)}>{t("common.edit")}</button><button type="button" className="link-button" onClick={() => removeLeave(item.id)}>{t("common.delete")}</button></span>}
                </div>
              ))}
              {canEdit && (
                <form key={editingLeave?.id || "new-leave"} onSubmit={saveLeave} style={{ marginTop: 14 }}>
                  <h4>{editingLeave ? t("scheduling.editLeave") : t("scheduling.addLeave")}</h4>
                  <FormGrid>
                    <Input label={t("common.startsAt")} name="starts_at" type="datetime-local" required />
                    <Input label={t("common.endsAt")} name="ends_at" type="datetime-local" required />
                    <Input label={t("common.reason")} name="reason" defaultValue={editingLeave?.reason || ""} />
                  </FormGrid>
                  <div className="inline-controls">
                    <Button>{editingLeave ? t("scheduling.updateLeave") : t("scheduling.saveLeave")}</Button>
                    {editingLeave && <button type="button" className="link-button" onClick={() => setEditingLeave(null)}>{t("common.cancel")}</button>}
                  </div>
                </form>
              )}
            </div>
          </div>
        )}
      </Card>
    </>
  );
}
