import { useEffect, useState } from "react";

import { getQueue, overrideQueue } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { localToday } from "../../utils/date";
import { Button, Card, ErrorBanner, LoadingState, StatusBadge } from "../ui";
import { Input } from "../forms";

export default function QueuePanel() {
  const { token, user } = useAuth();
  const [day, setDay] = useState(localToday);
  const [queue, setQueue] = useState([]);
  const [reason, setReason] = useState("");
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setQueue(await getQueue(token, day));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [token]);

  async function override() {
    setError("");
    try {
      await overrideQueue(token, selected, reason);
      setReason("");
      setSelected("");
      await load();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <Card>
      <div className="card-heading">
        <div><h2>FCFS queue</h2><p>Backend order is shown without reordering locally.</p></div>
        <div className="inline-controls">
          <Input label="Requested date" type="date" value={day} onChange={(event) => setDay(event.target.value)} />
          <Button onClick={load}>Load queue</Button>
        </div>
      </div>
      <ErrorBanner message={error} />
      {loading ? <LoadingState /> : queue.map((entry) => (
        <div className="list-row" key={entry.request.id}>
          <div>
            <strong>#{entry.position} · {entry.request.contact_name || "Contact missing"}</strong>
            <p>{entry.request.rental_type || "Machine not set"} · {entry.request.village || "Village not set"}</p>
          </div>
          {entry.override_reason
            ? <StatusBadge tone="warning">Override: {entry.override_reason}</StatusBadge>
            : <StatusBadge>FCFS</StatusBadge>}
        </div>
      ))}
      {user?.role === "admin" && (
        <div className="admin-action">
          <h3>Admin queue override</h3>
          <Input label="Request ID" value={selected} onChange={(event) => setSelected(event.target.value)} />
          <Input label="Required reason" value={reason} onChange={(event) => setReason(event.target.value)} />
          <Button disabled={!selected || reason.trim().length < 5} onClick={override}>Apply override</Button>
        </div>
      )}
    </Card>
  );
}
