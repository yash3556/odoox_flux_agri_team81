import { useEffect, useState } from "react";

import {
  createBooking,
  getBookings,
} from "../api";
import { useAuth } from "../auth/AuthContext";
import { Button, Card, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select, TextArea } from "../components/forms";
import CompleteRequestForm from "../components/booking/CompleteRequestForm";

const sourceOptions = [
  ["call", "Phone call"],
  ["missed_call", "Missed call"],
  ["whatsapp_voice_note", "WhatsApp voice note"],
  ["walk_in", "Walk-in"],
  ["sarpanch_group", "Sarpanch/group request"],
];

const rentalOptions = [
  ["tractor_rotavator", "Tractor + rotavator"],
  ["seed_drill", "Seed drill"],
  ["combine_harvester", "Combine harvester"],
  ["straw_reaper", "Straw reaper"],
  ["small_tool", "Small tool"],
];

export default function BookingsScreen() {
  const { token } = useAuth();
  const [requests, setRequests] = useState([]);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState(null);

  async function load() {
    setLoading(true);
    setError("");
    try {
      setRequests(await getBookings(token));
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
    setBusy(true);
    setError("");
    setNotice("");
    const form = new FormData(formElement);
    const area = form.get("reported_area_value");
    const rate = form.get("agreed_rate");
    const payload = {
      source: form.get("source"),
      farmer_id: form.get("farmer_id") || null,
      field_id: form.get("field_id") || null,
      contact_name: form.get("contact_name") || null,
      contact_mobile: form.get("contact_mobile") || null,
      village: form.get("village") || null,
      district: form.get("district") || null,
      rental_type: form.get("rental_type") || null,
      requested_date: form.get("requested_date") || null,
      reported_area_value: area ? Number(area) : null,
      reported_area_unit: area ? form.get("reported_area_unit") : null,
      crop: form.get("crop") || null,
      group_name: form.get("group_name") || null,
      group_size: form.get("group_size") ? Number(form.get("group_size")) : null,
      agreed_rate_paise: rate ? Math.round(Number(rate) * 100) : null,
      agreed_rate_basis: rate ? form.get("agreed_rate_basis") : null,
      notes: form.get("notes") || null,
    };
    try {
      await createBooking(token, payload);
      setNotice("Booking request saved.");
      formElement.reset();
      await load();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  const filtered = requests.filter((request) => {
    if (filter === "incomplete") return request.status === "needs_information";
    if (filter === "groups") return request.source === "sarpanch_group";
    return true;
  });

  return (
    <>
      <PageHeader
        eyebrow="Scenario 1"
        title="Booking requests"
        description="Save intake requests and clearly distinguish incomplete entries."
      />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <Card>
        <h2>New booking request</h2>
        <form onSubmit={create}>
          <FormGrid>
            <Select label="Source" name="source" options={sourceOptions} />
            <Select label="Rental type" name="rental_type" options={[["","Not set"],...rentalOptions]} />
            <Input label="Farmer ID" name="farmer_id" />
            <Input label="Field ID" name="field_id" />
            <Input label="Contact name" name="contact_name" />
            <Input label="Contact mobile" name="contact_mobile" />
            <Input label="Village" name="village" />
            <Input label="District" name="district" />
            <Input label="Requested date" name="requested_date" type="date" />
            <Input label="Reported area" name="reported_area_value" type="number" min="0" step="0.01" />
            <Select label="Area unit" name="reported_area_unit" options={[["acre","Acre"],["bigha","Bigha"]]} />
            <Input label="Crop" name="crop" />
            <Input label="Group name" name="group_name" />
            <Input label="Group size" name="group_size" type="number" min="1" />
            <Input label="Agreed rate (₹)" name="agreed_rate" type="number" min="0" step="0.01" />
            <Select label="Rate basis" name="agreed_rate_basis" options={[["per_hour","Per hour"],["per_acre","Per acre"],["per_day","Per day"],["per_job","Per job"]]} />
          </FormGrid>
          <TextArea label="Notes" name="notes" />
          <Button disabled={busy}>Save request</Button>
        </form>
      </Card>

      <Card>
        <div className="card-heading">
          <div><h2>Request list</h2><p>Data is loaded directly from the backend.</p></div>
          <select value={filter} onChange={(event) => setFilter(event.target.value)}>
            <option value="all">All requests</option>
            <option value="incomplete">Incomplete</option>
            <option value="groups">Sarpanch/group</option>
          </select>
        </div>
        {loading ? <LoadingState /> : filtered.length === 0 ? (
          <p>No requests match this filter.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Source</th><th>Contact</th><th>Machine</th><th>Date</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                {filtered.map((request) => (
                  <tr key={request.id}>
                    <td>{request.source}</td>
                    <td>{request.contact_name || "Missing"}</td>
                    <td>{request.rental_type || "Not set"}</td>
                    <td>{request.requested_date || "Not set"}</td>
                    <td><StatusBadge tone={request.status === "needs_information" ? "warning" : "success"}>{request.status}</StatusBadge></td>
                    <td>{request.status === "needs_information" && <button className="link-button" disabled={busy} onClick={() => setSelected(request)}>Complete</button>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {selected && (
        <Card>
          <h2>Complete request {selected.id}</h2>
          <CompleteRequestForm
            request={selected}
            onSaved={() => {
              setSelected(null);
              setNotice("Request updated.");
              load();
            }}
          />
        </Card>
      )}
    </>
  );
}
