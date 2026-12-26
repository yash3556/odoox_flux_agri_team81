import { useState } from "react";
import { useTranslation } from "react-i18next";

import { updateBooking } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { tEnum } from "../../i18n/helpers";
import { Button, ErrorBanner } from "../ui";
import { FormGrid, Input, Select, TextArea } from "../forms";

const rentalKeys = ["tractor_rotavator", "seed_drill", "combine_harvester", "straw_reaper", "small_tool"];

export default function CompleteRequestForm({ request, onSaved }) {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    const form = new FormData(event.currentTarget);
    const payload = {};
    for (const key of ["contact_name", "contact_mobile", "village", "district", "rental_type", "requested_date", "crop", "notes"]) {
      const value = String(form.get(key) ?? "").trim();
      if (value) payload[key] = value;
    }
    try { await updateBooking(token, request.id, payload); onSaved(); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  return (
    <form onSubmit={submit}>
      <ErrorBanner message={error} />
      <FormGrid>
        <Input label={t("page.contactName")} name="contact_name" defaultValue={request.contact_name || ""} />
        <Input label={t("page.contactMobile")} name="contact_mobile" defaultValue={request.contact_mobile || ""} />
        <Input label={t("common.village")} name="village" defaultValue={request.village || ""} />
        <Input label={t("common.district")} name="district" defaultValue={request.district || ""} />
        <Select label={t("page.rentalType")} name="rental_type" defaultValue={request.rental_type || ""} options={[["", t("common.keepCurrent")], ...rentalKeys.map((k) => [k, tEnum(t, k)])]} />
        <Input label={t("page.requestedDate")} name="requested_date" type="date" defaultValue={request.requested_date || ""} />
        <Input label={t("common.crop")} name="crop" defaultValue={request.crop || ""} />
      </FormGrid>
      <TextArea label={t("common.notes")} name="notes" defaultValue={request.notes || ""} />
      <Button disabled={busy}>{busy ? t("common.saving") : t("page.saveCompletion")}</Button>
    </form>
  );
}
