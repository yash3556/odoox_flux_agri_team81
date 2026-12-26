import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createReservation, getBookings, getReservations, listMachines, listOperators } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { tEnum } from "../../i18n/helpers";
import { localToday, toKolkataIso } from "../../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState } from "../ui";
import { FormGrid, Input, Select } from "../forms";
import RescheduleForm from "./RescheduleForm";

export default function ReservationPanel() {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [day, setDay] = useState("");
  const [reservations, setReservations] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [machines, setMachines] = useState([]);
  const [operators, setOperators] = useState([]);
  const [selectedMachines, setSelectedMachines] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [reservationData, bookingData, machineData, operatorData] = await Promise.all([
        getReservations(token, day), getBookings(token, { pageSize: 100 }), listMachines(token), listOperators(token),
      ]);
      setReservations(reservationData);
      setBookings(bookingData.filter((b) => b.status === "received" || b.status === "reviewed"));
      setMachines(machineData.filter((m) => m.is_active));
      setOperators(operatorData.filter((o) => o.is_active));
    } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token, day]);

  function toggleMachine(id) {
    setSelectedMachines((curr) => (curr.includes(id) ? curr.filter((x) => x !== id) : [...curr, id]));
  }

  async function create(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setError(""); setNotice("");
    const form = new FormData(formElement);
    try {
      await createReservation(token, {
        booking_request_id: form.get("booking_request_id"), machine_ids: selectedMachines,
        operator_id: form.get("operator_id"),
        starts_at: toKolkataIso(form.get("starts_at")), ends_at: toKolkataIso(form.get("ends_at")),
      });
      setSelectedMachines([]); formElement.reset();
      setNotice(t("scheduling.createReservation")); await load();
    } catch (requestError) { setError(requestError.message); }
  }

  return (
    <>
      <Card>
        <div className="card-heading">
          <div><h2>{t("scheduling.reservationsCount", { count: reservations.length })}</h2><p>{t("scheduling.reservationsSub")}</p></div>
          <div className="inline-controls">
            <Input label={t("scheduling.dayOptional")} type="date" value={day} onChange={(e) => setDay(e.target.value)} />
            {day && <button type="button" className="link-button" onClick={() => setDay("")}>{t("common.all")}</button>}
            <Button onClick={load}>{t("common.refresh")}</Button>
          </div>
        </div>
        <ErrorBanner message={error} />
        {notice && <div className="success-banner">{notice}</div>}
        {loading ? <LoadingState /> : reservations.length === 0 ? (
          <EmptyState title={t("scheduling.noReservations")} description={t("scheduling.noReservationsSub")} />
        ) : reservations.map((r) => (
          <div className="list-row" key={r.id}>
            <div><strong>{tEnum(t, r.rental_type)} · {r.village}</strong><p>{r.starts_at} → {r.ends_at} · {r.has_job ? t("scheduling.jobCreated") : t("scheduling.readyForJob")}</p></div>
            <button className="link-button" onClick={() => setSelected(r)}>{t("scheduling.reschedule")}</button>
          </div>
        ))}
      </Card>

      <Card>
        <h2>{t("scheduling.createReservation")}</h2>
        {bookings.length === 0 ? <p className="hint">{t("scheduling.noReadyBookings")}</p> : (
          <form onSubmit={create}>
            <FormGrid>
              <Select label={t("scheduling.bookingRequest")} name="booking_request_id" required options={bookings.map((b) => [b.id, `${b.contact_name || t("status.farmer")} · ${tEnum(t, b.rental_type)} · ${b.village} · ${b.requested_date}`])} />
              <Select label={t("common.operator")} name="operator_id" required options={[["", t("scheduling.selectOperator")], ...operators.map((o) => [o.id, `${o.employee_code} · ${o.name}`])]} />
              <Input label={t("common.startsAt")} name="starts_at" type="datetime-local" defaultValue={`${localToday()}T08:00`} required />
              <Input label={t("common.endsAt")} name="ends_at" type="datetime-local" defaultValue={`${localToday()}T10:00`} required />
            </FormGrid>
            <div style={{ margin: "12px 0" }}>
              <strong>{t("scheduling.selectMachines")}</strong>
              <div className="inline-controls" style={{ flexWrap: "wrap", marginTop: 6 }}>
                {machines.map((m) => (
                  <label key={m.id} style={{ display: "inline-flex", gap: 6, alignItems: "center", cursor: "pointer" }}>
                    <input type="checkbox" checked={selectedMachines.includes(m.id)} onChange={() => toggleMachine(m.id)} />
                    {m.code} · {m.name} ({tEnum(t, m.machine_type)})
                  </label>
                ))}
              </div>
            </div>
            <Button disabled={selectedMachines.length === 0}>{t("scheduling.createReservation")}</Button>
          </form>
        )}
      </Card>

      {selected && <Card><h2>{t("scheduling.rescheduleReservation")}</h2><RescheduleForm reservation={selected} onSaved={() => { setSelected(null); load(); }} /></Card>}
    </>
  );
}
