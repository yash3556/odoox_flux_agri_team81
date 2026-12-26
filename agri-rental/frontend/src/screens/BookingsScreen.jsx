import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { createBooking, getBookings } from "../api";
import { useAuth } from "../auth/AuthContext";
import { tEnum } from "../i18n/helpers";
import { Button, Card, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select, TextArea } from "../components/forms";
import CompleteRequestForm from "../components/booking/CompleteRequestForm";

const sourceKeys = ["call", "missed_call", "whatsapp_voice_note", "walk_in", "sarpanch_group"];
const rentalKeys = ["tractor_rotavator", "seed_drill", "combine_harvester", "straw_reaper", "small_tool"];

export default function BookingsScreen() {
  const { token } = useAuth();
  const { t } = useTranslation();
  const [requests, setRequests] = useState([]);
  const [source, setSource] = useState("call");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState(null);
  const editCardRef = useRef(null);

  useEffect(() => {
    if (selected && editCardRef.current?.scrollIntoView) {
      editCardRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [selected]);

  async function load() {
    setLoading(true);
    setError("");
    try { setRequests(await getBookings(token)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function create(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setBusy(true); setError(""); setNotice("");
    const form = new FormData(formElement);
    const area = form.get("reported_area_value");
    const isGroup = source === "sarpanch_group";
    const rate = isGroup ? form.get("agreed_rate") : null;
    const payload = {
      source,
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
      group_name: isGroup ? form.get("group_name") || null : null,
      group_size: isGroup && form.get("group_size") ? Number(form.get("group_size")) : null,
      agreed_rate_paise: rate ? Math.round(Number(rate) * 100) : null,
      agreed_rate_basis: rate ? form.get("agreed_rate_basis") : null,
      notes: form.get("notes") || null,
    };
    try {
      await createBooking(token, payload);
      setNotice(t("page.saveRequest"));
      formElement.reset();
      setSource("call");
      await load();
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  const filtered = requests.filter((request) => {
    if (filter === "incomplete") return request.status === "needs_information";
    if (filter === "groups") return request.source === "sarpanch_group";
    return true;
  });

  return (
    <>
      <PageHeader eyebrow={t("screens.bookingsEyebrow")} title={t("screens.bookingsTitle")} description={t("screens.bookingsSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <Card>
        <h2>{t("page.newBooking")}</h2>
        <form onSubmit={create}>
          <FormGrid>
            <Select label={t("common.source")} name="source" value={source} onChange={(e) => setSource(e.target.value)} options={sourceKeys.map((k) => [k, tEnum(t, k)])} />
            <Select label={t("page.rentalType")} name="rental_type" options={[["", t("common.notSet")], ...rentalKeys.map((k) => [k, tEnum(t, k)])]} />
            <Input label={t("page.farmerIdOpt")} name="farmer_id" />
            <Input label={t("page.fieldIdOpt")} name="field_id" />
            <Input label={t("page.contactName")} name="contact_name" />
            <Input label={t("page.contactMobile")} name="contact_mobile" />
            <Input label={t("common.village")} name="village" />
            <Input label={t("common.district")} name="district" />
            <Input label={t("page.requestedDate")} name="requested_date" type="date" />
            <Input label={t("page.reportedArea")} name="reported_area_value" type="number" min="0" step="0.01" />
            <Select label={t("page.areaUnit")} name="reported_area_unit" options={[["acre", tEnum(t, "acre")], ["bigha", tEnum(t, "bigha")]]} />
            <Input label={t("common.crop")} name="crop" />
            {source === "sarpanch_group" && (
              <>
                <Input label={t("page.groupName")} name="group_name" />
                <Input label={t("page.groupSize")} name="group_size" type="number" min="1" />
                <Input label={t("page.agreedRate")} name="agreed_rate" type="number" min="0" step="0.01" />
                <Select label={t("page.rateBasis")} name="agreed_rate_basis" options={[["per_hour", tEnum(t, "per_hour")], ["per_acre", tEnum(t, "per_acre")], ["per_day", tEnum(t, "per_day")], ["per_job", tEnum(t, "per_job")]]} />
              </>
            )}
          </FormGrid>
          {source !== "sarpanch_group" && <p className="hint">{t("page.standardRateHint")}</p>}
          <TextArea label={t("common.notes")} name="notes" />
          <Button disabled={busy}>{t("page.saveRequest")}</Button>
        </form>
      </Card>

      <Card>
        <div className="card-heading">
          <div><h2>{t("page.requestList")}</h2><p>{t("page.requestListSub")}</p></div>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="all">{t("page.allRequests")}</option>
            <option value="incomplete">{t("page.incomplete")}</option>
            <option value="groups">{t("page.groups")}</option>
          </select>
        </div>
        {loading ? <LoadingState /> : filtered.length === 0 ? <p>{t("page.noRequestsMatch")}</p> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>{t("common.source")}</th><th>{t("common.contact")}</th><th>{t("common.machine")}</th><th>{t("common.date")}</th><th>{t("common.status")}</th><th>{t("common.action")}</th></tr></thead>
              <tbody>
                {filtered.map((request) => (
                  <tr key={request.id}>
                    <td>{tEnum(t, request.source)}</td>
                    <td>{request.contact_name || t("common.missing")}</td>
                    <td>{request.rental_type ? tEnum(t, request.rental_type) : t("common.notSet")}</td>
                    <td>{request.requested_date || t("common.notSet")}</td>
                    <td><StatusBadge tone={request.status === "needs_information" ? "warning" : "success"}>{request.status}</StatusBadge></td>
                    <td>
                      {request.status === "needs_information" ? (
                        <button className="link-button" disabled={busy} onClick={() => setSelected(request)}>{t("page.complete")}</button>
                      ) : (
                        <>
                          <button className="link-button" disabled={busy} onClick={() => setSelected(request)}>{t("common.edit")}</button>
                          {" · "}
                          <Link className="text-link" to="/app/scheduling">{t("page.scheduleLink")}</Link>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {selected && (
        <div ref={editCardRef}>
          <Card>
            <div className="card-heading">
              <h2>{selected.status === "needs_information" ? t("page.complete") : t("common.edit")} · {selected.contact_name || selected.id.slice(0, 8)}</h2>
              <button type="button" className="link-button" onClick={() => setSelected(null)}>{t("common.cancel")}</button>
            </div>
            <CompleteRequestForm key={selected.id} request={selected} onSaved={() => { setSelected(null); setNotice(t("page.saveCompletion")); load(); }} />
          </Card>
        </div>
      )}
    </>
  );
}
