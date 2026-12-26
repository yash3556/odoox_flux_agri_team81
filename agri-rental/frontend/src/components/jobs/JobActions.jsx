import { useState } from "react";

import {
  completeJob,
  confirmFarmer,
  recordReadings,
  startJob,
  uploadCompletionPhoto,
} from "../../api";
import { Button, ErrorBanner } from "../ui";
import { FormGrid, Input, TextArea } from "../forms";

export default function JobActions({ job, token, onUpdated }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      onUpdated(await action());
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function start(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => startJob(token, job.id, Number(form.get("start_meter"))));
  }

  async function readings(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => recordReadings(token, job.id, {
      end_hour_meter: Number(form.get("end_meter")),
      actual_area_acres: Number(form.get("area")),
    }));
  }

  async function photo(event) {
    event.preventDefault();
    const file = event.currentTarget.elements.file.files[0];
    if (file) await run(() => uploadCompletionPhoto(token, job.id, file));
  }

  async function confirm(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await run(() => confirmFarmer(token, job.id, {
      confirmed: form.get("confirmed") === "yes",
      confirmed_by: form.get("confirmed_by"),
      remarks: form.get("remarks") || null,
    }));
  }

  return (
    <div className="job-actions">
      <ErrorBanner message={error} />
      {job.status === "scheduled" && (
        <form onSubmit={start}>
          <FormGrid><Input label="Start hour meter" name="start_meter" type="number" min="0" step="0.1" required /></FormGrid>
          <Button disabled={busy}>Start job</Button>
        </form>
      )}
      {job.status === "in_progress" && (
        <>
          <form onSubmit={readings}>
            <FormGrid>
              <Input label="End hour meter" name="end_meter" type="number" min="0" step="0.1" required />
              <Input label="Actual area (acres)" name="area" type="number" min="0" step="0.01" required />
            </FormGrid>
            <Button disabled={busy}>Save readings</Button>
          </form>
          <form onSubmit={photo}>
            <Input label="Completion photo" name="file" type="file" accept="image/jpeg,image/png" required />
            <Button disabled={busy}>Upload photo</Button>
          </form>
          <div className="notice-banner">
            Existing backend confirmation is manually entered. OTP verification is unavailable.
          </div>
          <form onSubmit={confirm}>
            <FormGrid>
              <Input label="Farmer name entered by staff" name="confirmed_by" required />
              <select name="confirmed"><option value="yes">Farmer confirms</option><option value="no">Farmer rejects</option></select>
            </FormGrid>
            <TextArea label="Remarks" name="remarks" />
            <Button disabled={busy}>Save manual confirmation</Button>
          </form>
        </>
      )}
      {job.status === "awaiting_confirmation" && (
        <Button disabled={busy} onClick={() => run(() => completeJob(token, job.id))}>
          Generate bill and complete
        </Button>
      )}
    </div>
  );
}
