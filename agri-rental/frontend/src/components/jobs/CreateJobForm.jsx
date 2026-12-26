import { useState } from "react";

import { createJob } from "../../api";
import { Button, Card, ErrorBanner } from "../ui";
import { Input } from "../forms";

export default function CreateJobForm({ token, onSaved }) {
  const [reservationId, setReservationId] = useState("");
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      await createJob(token, reservationId);
      setReservationId("");
      onSaved();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <Card>
      <h2>Create job from reservation</h2>
      <ErrorBanner message={error} />
      <form onSubmit={submit}>
        <Input
          label="Reservation ID"
          value={reservationId}
          onChange={(event) => setReservationId(event.target.value)}
          required
        />
        <Button>Create job</Button>
      </form>
    </Card>
  );
}
