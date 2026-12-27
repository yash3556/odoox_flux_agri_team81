import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";

import { createReservation, getAvailabilityPreview, getEligibleBookings } from "../../api";
import { tEnum } from "../../i18n/helpers";
import { toKolkataIso } from "../../utils/date";
import { Button, ErrorBanner, StatusBadge } from "../ui";
import { FormGrid, Input } from "../forms";

export default function SmartReservationForm({ token, onCreated, refreshKey = 0 }) {
  const { t } = useTranslation();
  const [eligible, setEligible] = useState([]);
  const [bookingId, setBookingId] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [endsAt, setEndsAt] = useState("");
  const [operatorId, setOperatorId] = useState("");
  const [machineIds, setMachineIds] = useState([]);
  const [preview, setPreview] = useState(null);
  const [bookingSearch, setBookingSearch] = useState("");
  const [opSearch, setOpSearch] = useState("");
  const [machineSearch, setMachineSearch] = useState("");
  const [confirming, setConfirming] = useState(false);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadBookings() {
    setLoadingList(true); setError("");
    try {
      const list = await getEligibleBookings(token);
      setEligible(list);
      if (bookingId && !list.some((b) => b.id === bookingId)) {
        setBookingId(""); setPreview(null); setOperatorId(""); setMachineIds([]);
      }
    } catch (err) { setError(err.message); }
    finally { setLoadingList(false); }
  }

  useEffect(() => { loadBookings(); }, [token, refreshKey]);

  const selectedBooking = useMemo(
    () => eligible.find((b) => b.id === bookingId) || null,
    [eligible, bookingId],
  );

  function selectBooking(booking) {
    setBookingId(booking.id);
    setStartsAt(`${booking.requested_date}T08:00`);
    setEndsAt(`${booking.requested_date}T10:00`);
    setOperatorId(""); setMachineIds([]); setConfirming(false); setError(""); setNotice("");
  }

  const timeValid = Boolean(bookingId && startsAt && endsAt && endsAt > startsAt);

  useEffect(() => {
    if (!timeValid) { setPreview(null); return; }
    let active = true;
    const timer = setTimeout(async () => {
      setLoadingPreview(true);
      try {
        const res = await getAvailabilityPreview(token, {
          booking_request_id: bookingId,
          starts_at: toKolkataIso(startsAt),
          ends_at: toKolkataIso(endsAt),
          machine_ids: machineIds,
          operator_id: operatorId || null,
        });
        if (active) setPreview(res);
      } catch (err) { if (active) { setPreview(null); setError(err.message); } }
      finally { if (active) setLoadingPreview(false); }
    }, 220);
    return () => { active = false; clearTimeout(timer); };
  }, [token, bookingId, startsAt, endsAt, machineIds, operatorId, timeValid]);

  function toggleMachine(id) {
    setConfirming(false);
    const maxAllowed = Math.max(1, selectedBooking?.required_machine_types?.length || 1);
    setMachineIds((curr) => {
      if (curr.includes(id)) return curr.filter((x) => x !== id);
      if (curr.length >= maxAllowed) return [...curr.slice(1), id];
      return [...curr, id];
    });
  }

  async function submit() {
    setBusy(true); setError(""); setNotice("");
    try {
      await createReservation(token, {
        booking_request_id: bookingId,
        machine_ids: machineIds,
        operator_id: operatorId,
        starts_at: toKolkataIso(startsAt),
        ends_at: toKolkataIso(endsAt),
      });
      setNotice(t("reservation.createdOk"));
      setBookingId(""); setStartsAt(""); setEndsAt("");
      setOperatorId(""); setMachineIds([]); setPreview(null); setConfirming(false);
      await loadBookings();
      onCreated();
    } catch (err) {
      setError(err.message);
      setConfirming(false);
    } finally { setBusy(false); }
  }

  const filteredBookings = eligible.filter((b) =>
    `${b.farmer_name} ${b.rental_type} ${b.village} ${b.requested_date}`.toLowerCase().includes(bookingSearch.toLowerCase()),
  );
  const filteredOps = (preview?.operators || []).filter((o) =>
    `${o.employee_code} ${o.name}`.toLowerCase().includes(opSearch.toLowerCase()),
  );
  const filteredMachines = (preview?.machines || []).filter((m) =>
    `${m.code} ${m.name} ${m.registration_number || ""} ${m.machine_type}`.toLowerCase().includes(machineSearch.toLowerCase()),
  );
  const selectedOp = (preview?.operators || []).find((o) => o.id === operatorId);
  const selectedMs = (preview?.machines || []).filter((m) => machineIds.includes(m.id));
  const reqTypes = (selectedBooking?.required_machine_types || []).map((k) => tEnum(t, k)).join(" + ");

  return (
    <div className="sr-sections">
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <div className="sr-step">
        <div className="sr-step__head">
          <h3>{t("reservation.stepBooking")}</h3>
          {selectedBooking && <span className="sr-step__badge">{tEnum(t, selectedBooking.rental_type)} · {selectedBooking.requested_date}</span>}
        </div>
        <input className="sr-search" type="search" value={bookingSearch} onChange={(e) => setBookingSearch(e.target.value)} placeholder={t("reservation.searchBookings")} aria-label={t("reservation.searchBookings")} />
        {loadingList ? <p className="hint">{t("common.loading")}</p> : filteredBookings.length === 0 ? (
          <p className="hint">{t("reservation.noEligible")}</p>
        ) : (
          <div className="sr-list">
            {filteredBookings.map((b) => (
              <button key={b.id} type="button" className={`sr-option${bookingId === b.id ? " is-selected" : ""}`} disabled={!b.schedulable} onClick={() => selectBooking(b)}>
                <div className="sr-option__top">
                  <strong>{b.farmer_name}</strong>
                  <StatusBadge tone={b.queue_position === 1 ? "success" : "neutral"}>{b.queue_position ? `#${b.queue_position}` : b.status}</StatusBadge>
                </div>
                <small>{tEnum(t, b.rental_type)} · {b.village} · {b.requested_date}</small>
                {!b.schedulable && <span className="sr-reason">{t("errors.RENTAL_TYPE_NOT_SCHEDULABLE")}</span>}
              </button>
            ))}
          </div>
        )}
      </div>

      {selectedBooking && (
        <>
          <div className="sr-step">
            <div className="sr-step__head">
              <h3>{t("reservation.stepDateTime")}</h3>
              {preview && <span className="sr-step__badge">{t("reservation.durationMins", { mins: preview.duration_minutes })}</span>}
            </div>
            <FormGrid>
              <Input label={t("common.startsAt")} type="datetime-local" value={startsAt} onChange={(e) => { setStartsAt(e.target.value); setConfirming(false); }} required />
              <Input label={t("common.endsAt")} type="datetime-local" value={endsAt} onChange={(e) => { setEndsAt(e.target.value); setConfirming(false); }} required />
            </FormGrid>
            {startsAt && endsAt && endsAt <= startsAt && <p className="sr-reason">{t("validation.leaveEndAfterStart")}</p>}
          </div>

          <div className="sr-step">
            <div className="sr-step__head">
              <h3>{t("reservation.stepOperator")}</h3>
              {loadingPreview && <small className="hint">{t("reservation.previewLoading")}</small>}
            </div>
            <input className="sr-search" type="search" value={opSearch} onChange={(e) => setOpSearch(e.target.value)} placeholder={t("reservation.searchOperators")} aria-label={t("reservation.searchOperators")} />
            <div className="sr-list">
              {filteredOps.map((op) => (
                <button key={op.id} type="button" disabled={!op.available} className={`sr-option${operatorId === op.id ? " is-selected" : ""}`} onClick={() => { setOperatorId(op.id); setConfirming(false); }}>
                  <div className="sr-option__top">
                    <strong>{op.employee_code} · {op.name}</strong>
                    <StatusBadge tone={op.available ? "success" : "warning"}>{op.available ? t("reservation.availNow") : t("reservation.unavailNow")}</StatusBadge>
                  </div>
                  <small>{op.shift_summary ? t("reservation.shift", { shift: op.shift_summary }) : t("reservation.noShift")} · {t("reservation.assignedCount", { count: op.existing_assignments })}</small>
                  {op.travel_minutes > 0 && <small>{t("reservation.travelEst", { mins: op.travel_minutes })}</small>}
                  {!op.available && <span className="sr-reason">{op.reason_code ? t(`errors.${op.reason_code}`, { defaultValue: op.reason }) : op.reason}</span>}
                </button>
              ))}
            </div>
          </div>

          <div className="sr-step">
            <div className="sr-step__head">
              <h3>{t("reservation.stepMachines")}</h3>
              {reqTypes && <span className="sr-step__badge">{t("reservation.requiresTypes", { types: reqTypes })}</span>}
            </div>
            <input className="sr-search" type="search" value={machineSearch} onChange={(e) => setMachineSearch(e.target.value)} placeholder={t("reservation.searchMachines")} aria-label={t("reservation.searchMachines")} />
            <div className="sr-list">
              {filteredMachines.map((m) => (
                <button key={m.id} type="button" disabled={!m.available} className={`sr-option${machineIds.includes(m.id) ? " is-selected" : ""}`} onClick={() => toggleMachine(m.id)}>
                  <div className="sr-option__top">
                    <strong>{m.code} · {m.name}</strong>
                    <StatusBadge tone={m.available ? "success" : m.compatible ? "warning" : "neutral"}>
                      {!m.compatible ? t("reservation.incompatible") : m.available ? t("reservation.availNow") : t("reservation.unavailNow")}
                    </StatusBadge>
                  </div>
                  <small>{tEnum(t, m.machine_type)}{m.registration_number ? ` · ${m.registration_number}` : ""}</small>
                  {!m.available && m.reason && <span className="sr-reason">{m.reason_code ? t(`errors.${m.reason_code}`, { defaultValue: m.reason }) : m.reason}</span>}
                </button>
              ))}
            </div>
          </div>

          {preview && (
            <div className="sr-preview">
              <h3>{t("reservation.stepPreview")}</h3>
              <div className="sr-preview__grid">
                <div><small>{t("common.operator")}</small><strong>{selectedOp ? `${selectedOp.name} (${selectedOp.shift_summary || "—"})` : "—"}</strong></div>
                <div><small>{t("common.machines")}</small><strong>{selectedMs.length ? selectedMs.map((m) => m.code).join(" + ") : "—"}</strong></div>
                <div><small>{t("reservation.duration")}</small><strong>{t("reservation.durationMins", { mins: preview.duration_minutes })}</strong></div>
                <div><small>{t("scheduling.travel")}</small><strong>{preview.travel_estimate_minutes} min</strong></div>
              </div>
              {preview.conflicts.length > 0 ? (
                <ul className="sr-conflicts">
                  {preview.conflicts.map((c, idx) => <li key={idx}>{c.code ? t(`errors.${c.code}`, { defaultValue: c.message }) : c.message}</li>)}
                </ul>
              ) : preview.can_create && <p className="sr-ok">{t("reservation.readyToConfirm")}</p>}

              <div className="sr-confirm-box">
                {!confirming ? (
                  <Button type="button" disabled={!preview.can_create || busy} onClick={() => setConfirming(true)}>
                    {t("reservation.reviewConfirm")}
                  </Button>
                ) : (
                  <>
                    <Button type="button" disabled={busy || !preview.can_create} onClick={submit}>
                      {busy ? t("common.saving") : t("reservation.confirmCreate")}
                    </Button>
                    <button type="button" className="link-button" onClick={() => setConfirming(false)}>
                      {t("reservation.backEdit")}
                    </button>
                  </>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
