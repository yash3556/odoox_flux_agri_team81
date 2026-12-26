import { useState } from "react";

import { updateBooking } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { Button, ErrorBanner } from "../ui";
import { FormGrid, Input, Select, TextArea } from "../forms";

const rentalOptions = [
  ["tractor_rotavator", "Tractor + rotavator"],
  ["seed_drill", "Seed drill"],
  ["combine_harvester", "Combine harvester"],
  ["straw_reaper", "Straw reaper"],
  ["small_tool", "Small tool"],
];

export default function CompleteRequestForm({ request, onSaved }) {
  const { token } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    const payload = {
      contact_name: form.get("contact_name") || null,
      contact_mobile: form.get("contact_mobile") || null,
      village: form.get("village") || null,
      district: form.get("district") || null,
      rental_type: form.get("rental_type") || null,
      requested_date: form.get("requested_date") || null,
      crop: form.get("crop") || null,
      notes: form.get("notes") || null,
    };
    try {
      await updateBooking(token, request.id, payload);
      onSaved();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <ErrorBanner message={error} />
      <FormGrid>
        <Input label="Contact name" name="contact_name" defaultValue={request.contact_name || ""} />
        <Input label="Contact mobile" name="contact_mobile" defaultValue={request.contact_mobile || ""} />
        <Input label="Village" name="village" defaultValue={request.village || ""} />
        <Input label="District" name="district" defaultValue={request.district || ""} />
        <Select label="Rental type" name="rental_type" options={rentalOptions} />
        <Input label="Requested date" name="requested_date" type="date" defaultValue={request.requested_date || ""} />
        <Input label="Crop" name="crop" defaultValue={request.crop || ""} />
      </FormGrid>
      <TextArea label="Notes" name="notes" defaultValue={request.notes || ""} />
      <Button disabled={busy}>Save completion</Button>
    </form>
  );
}
