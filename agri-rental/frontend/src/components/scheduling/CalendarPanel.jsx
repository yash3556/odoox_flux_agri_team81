import { useEffect, useState } from "react";

import {
  getDayCalendar,
  getOperatorLeave,
  listOperators,
} from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { localToday } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState } from "../ui";
import { Input, Select } from "../forms";

export default function CalendarPanel() {
  const { token } = useAuth();
  const [day, setDay] = useState(localToday);
  const [calendar, setCalendar] = useState(null);
  const [operators, setOperators] = useState([]);
  const [operatorId, setOperatorId] = useState("");
  const [leave, setLeave] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [dayData, operatorData] = await Promise.all([
        getDayCalendar(token, day),
        listOperators(token),
      ]);
      setCalendar(dayData);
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

  async function loadLeave() {
    setError("");
    try {
      setLeave(await getOperatorLeave(token, operatorId));
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <>
      <Card>
        <div className="card-heading">
          <div><h2>Day availability</h2><p>Backend-calculated machine and operator windows.</p></div>
          <div className="inline-controls">
            <Input label="Day" type="date" value={day} onChange={(event) => setDay(event.target.value)} />
            <Button onClick={load}>Load</Button>
          </div>
        </div>
        <ErrorBanner message={error} />
        {loading ? <LoadingState /> : calendar && (
          <div className="screen-grid screen-grid--two">
            <div>
              <h3>Machines</h3>
              {calendar.machines.map((machine) => (
                <div className="list-row" key={machine.id}>
                  <div><strong>{machine.code}</strong><p>{machine.name}</p></div>
                  <span>{machine.available_windows.length} free window(s)</span>
                </div>
              ))}
            </div>
            <div>
              <h3>Operators</h3>
              {calendar.operators.map((operator) => (
                <div className="list-row" key={operator.id}>
                  <div><strong>{operator.employee_code}</strong><p>{operator.name}</p></div>
                  <span>{operator.available_windows.length} free window(s)</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>

      <Card>
        <h2>Operator leave</h2>
        <p>Shift schedule retrieval is not exposed by the current backend.</p>
        <div className="inline-controls">
          <Select
            label="Operator"
            value={operatorId}
            onChange={(event) => setOperatorId(event.target.value)}
            options={[["", "Select operator"], ...operators.map((item) => [item.id, item.name])]}
          />
          <Button disabled={!operatorId} onClick={loadLeave}>Load leave</Button>
        </div>
        {leave.map((item) => (
          <div className="list-row" key={item.id}>
            <div><strong>{item.reason || "Leave"}</strong><p>{item.starts_at} → {item.ends_at}</p></div>
          </div>
        ))}
      </Card>
    </>
  );
}
