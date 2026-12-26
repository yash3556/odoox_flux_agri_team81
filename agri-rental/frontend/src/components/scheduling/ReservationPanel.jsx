import { useEffect, useState } from "react";

import {
  createReservation,
  getReservations,
  listMachines,
  listOperators,
} from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { localToday } from "../../utils/date";
import { toKolkataIso } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState } from "../ui";
import { FormGrid, Input, Select } from "../forms";
import RescheduleForm from "./RescheduleForm";

export default function ReservationPanel() {
  const { token } = useAuth();
  const [day, setDay] = useState(localToday);
  const [reservations, setReservations] = useState([]);
  const [machines, setMachines] = useState([]);
  const [operators, setOperators] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [reservationData, machineData, operatorData] = await Promise.all([
        getReservations(token, day),
        listMachines(token),
        listOperators(token),
      ]);
      setReservations(reservationData);
      setMachines(machineData);
      setOperators(operatorData);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [token]);

  async function create(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setError("");
    const form = new FormData(formElement);
    const payload = {
      booking_request_id: form.get("booking_request_id"),
      machine_ids: form.get("machine_ids").split(",").map((value) => value.trim()).filter(Boolean),
      operator_id: form.get("operator_id"),
      starts_at: toKolkataIso(form.get("starts_at")),
      ends_at: toKolkataIso(form.get("ends_at")),
    };
    try {
      await createReservation(token, payload);
      formElement.reset();
      await load();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <>
      <Card>
        <div className="card-heading">
          <div><h2>Reservations</h2><p>Machine/operator combinations are validated by the backend.</p></div>
          <div className="inline-controls">
            <Input label="Day" type="date" value={day} onChange={(event) => setDay(event.target.value)} />
            <Button onClick={load}>Load</Button>
          </div>
        </div>
        <p className="notice-banner">
          Rescheduling history is unavailable because the current reservation
          response does not expose history.
        </p>
        <ErrorBanner message={error} />
        {loading ? <LoadingState /> : reservations.map((reservation) => (
          <div className="list-row" key={reservation.id}>
            <div>
              <strong>{reservation.rental_type} · {reservation.village}</strong>
              <p>{reservation.starts_at} → {reservation.ends_at}</p>
            </div>
            <button className="link-button" onClick={() => setSelected(reservation)}>Reschedule</button>
          </div>
        ))}
      </Card>

      <Card>
        <h2>Create reservation</h2>
        <form onSubmit={create}>
          <FormGrid>
            <Input label="Booking request ID" name="booking_request_id" required />
            <Input label="Machine IDs (comma separated)" name="machine_ids" required />
            <Select
              label="Operator"
              name="operator_id"
              options={[["", "Select operator"], ...operators.map((item) => [item.id, item.name])]}
            />
            <Input label="Starts at" name="starts_at" type="datetime-local" required />
            <Input label="Ends at" name="ends_at" type="datetime-local" required />
          </FormGrid>
          <p className="hint">Available machines: {machines.map((item) => `${item.code}:${item.id}`).join(", ") || "none"}</p>
          <Button>Create reservation</Button>
        </form>
      </Card>

      {selected && (
        <Card>
          <h2>Reschedule reservation</h2>
          <RescheduleForm reservation={selected} onSaved={() => { setSelected(null); load(); }} />
        </Card>
      )}
    </>
  );
}
