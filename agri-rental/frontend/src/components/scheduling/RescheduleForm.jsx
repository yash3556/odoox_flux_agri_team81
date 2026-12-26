import { useState } from "react";
import { useTranslation } from "react-i18next";

import { rescheduleReservation } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { toKolkataIso } from "../../utils/date";
import { Button, ErrorBanner } from "../ui";
import { FormGrid, Input, TextArea } from "../forms";

export default function RescheduleForm({ reservation, onSaved }) {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    const form = new FormData(event.currentTarget);
    const payload = {
      booking_request_id: reservation.booking_request_id,
      machine_ids: form.get("machine_ids").split(",").map((v) => v.trim()).filter(Boolean),
      operator_id: form.get("operator_id"),
      starts_at: toKolkataIso(form.get("starts_at")),
      ends_at: toKolkataIso(form.get("ends_at")),
      reason: form.get("reason"),
    };
    try { await rescheduleReservation(token, reservation.id, payload); onSaved(); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  return (
    <form onSubmit={submit}>
      <ErrorBanner message={error} />
      <FormGrid>
        <Input label={t("subpanels.machineIdsComma")} name="machine_ids" defaultValue={reservation.machine_ids.join(",")} required />
        <Input label={t("subpanels.operatorId")} name="operator_id" defaultValue={reservation.operator_id} required />
        <Input label={t("common.startsAt")} name="starts_at" type="datetime-local" required />
        <Input label={t("common.endsAt")} name="ends_at" type="datetime-local" required />
      </FormGrid>
      <TextArea label={t("subpanels.rescheduleReason")} name="reason" minLength={5} required />
      <Button disabled={busy}>{t("subpanels.saveReschedule")}</Button>
    </form>
  );
}
