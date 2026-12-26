import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { fetchPaymentReceiptHtml, getReceivables, listPayments, recordPayment, rejectPaymentClaim, verifyPaymentClaim } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { localToday } from "../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function PaymentsScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language, decimals: 2 });
  const [receivables, setReceivables] = useState(null);
  const [payments, setPayments] = useState([]);
  const [filters, setFilters] = useState({ village: "", method: "", start_date: "", end_date: "" });
  const [method, setMethod] = useState("cash");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load(nextFilters = filters) {
    setLoading(true); setError("");
    try {
      const [rec, pay] = await Promise.all([getReceivables(token), listPayments(token, nextFilters)]);
      setReceivables(rec); setPayments(pay);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(filters); }, [token]);

  async function submitPayment(event) {
    event.preventDefault(); const formEl = event.currentTarget;
    setBusy(true); setError(""); setNotice("");
    const f = new FormData(formEl);
    try {
      const res = await recordPayment(token, f.get("bill_id"), {
        amount_paise: Math.round(Number(f.get("amount")) * 100), method,
        reference_number: f.get("reference") || null,
        payment_date: f.get("payment_date") || localToday(),
        notes: f.get("notes") || null,
        idempotency_key: `${f.get("bill_id")}-${Date.now()}`,
        gateway_payment_id: method === "online" ? f.get("gateway_payment_id") || null : null,
        gateway_status: method === "online" ? f.get("gateway_status") || "pending" : null,
      });
      formEl.reset(); setMethod("cash");
      setNotice(res.receipt_number);
      await load(filters);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function openReceipt(paymentId) {
    try {
      const html = await fetchPaymentReceiptHtml(token, paymentId);
      const win = window.open("", "_blank");
      if (win) { win.document.write(html); win.document.close(); }
    } catch (err) { setError(err.message); }
  }

  async function verifyClaim(paymentId) {
    setError(""); setNotice("");
    try {
      const res = await verifyPaymentClaim(token, paymentId);
      setNotice(`${res.receipt_number} · ${tEnum(t, res.invoice_status)}`);
      await load(filters);
    } catch (err) { setError(err.message); }
  }

  async function rejectClaim(paymentId) {
    if (!window.confirm(t("common.reject") + "?")) return;
    setError(""); setNotice("");
    try { await rejectPaymentClaim(token, paymentId); setNotice(tEnum(t, "rejected")); await load(filters); }
    catch (err) { setError(err.message); }
  }

  const openInvoices = receivables?.invoices || [];

  return (
    <>
      <PageHeader
        eyebrow={user?.role === "owner" ? t("screens.paymentsEyebrowOwner") : t("screens.paymentsEyebrow")}
        title={t("screens.paymentsTitle")}
        description={t("screens.paymentsSub")}
      />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}

      <div className="summary-grid">
        <Card><small>{t("page.issuedInvoices")}</small><strong>{receivables?.total_issued_count ?? 0}</strong></Card>
        <Card><small>{t("page.moneyReceived")}</small><strong>{fmt(receivables?.total_collected_paise)}</strong></Card>
        <Card><small>{t("page.totalOutstanding")}</small><strong>{fmt(receivables?.total_outstanding_paise)}</strong></Card>
        <Card><small>{t("page.partiallyPaid")}</small><strong>{receivables?.partially_paid_count ?? 0}</strong></Card>
        <Card><small>{t("page.fullyPaid")}</small><strong>{receivables?.fully_paid_count ?? 0}</strong></Card>
        <Card><small>{t("page.draftNotPayable")}</small><strong>{receivables?.draft_count ?? 0}</strong></Card>
      </div>

      {canEdit && (
        <Card>
          <h2>{t("page.recordPayment")}</h2>
          {openInvoices.length === 0 ? (
            <EmptyState
              title={t("page.noUnpaidInvoices")}
              description={t("page.noUnpaidSub")}
              action={<div className="inline-controls"><Link className="text-link" to="/app/jobs">{t("page.openJobs")}</Link><Link className="text-link" to="/app/billing">{t("page.viewInvoices")}</Link></div>}
            />
          ) : (
            <form onSubmit={submitPayment}>
              <FormGrid>
                <Select label={t("page.selectInvoice")} name="bill_id" required options={openInvoices.map((b) => [b.id, `${b.invoice_number || b.id.slice(0, 8)} · ${b.farmer_name} (${b.village}) · ${fmt(b.amount_paise)} · ${t("common.due")} ${fmt(b.balance_paise)}`])} />
                <Input label={t("page.amountRupees")} name="amount" type="number" min="0.01" step="0.01" required />
                <Select label={t("page.paymentMethod")} name="method" value={method} onChange={(e) => setMethod(e.target.value)} options={[["cash", tEnum(t, "cash")], ["upi", tEnum(t, "upi")], ["bank_transfer", tEnum(t, "bank_transfer")], ["online", tEnum(t, "online")]]} />
                <Input label={t("page.paymentDate")} name="payment_date" type="date" defaultValue={localToday()} required />
                <Input label={t("page.txRef")} name="reference" />
                <Input label={t("common.notes")} name="notes" />
                {method === "online" && (
                  <>
                    <Input label={t("subpanels.gatewayId")} name="gateway_payment_id" />
                    <Select label={t("common.status")} name="gateway_status" options={[["pending", tEnum(t, "pending")], ["failed", tEnum(t, "failed")], ["verified", tEnum(t, "verified")]]} />
                  </>
                )}
              </FormGrid>
              <Button disabled={busy}>{busy ? t("page.recording") : t("page.recordPaymentBtn")}</Button>
            </form>
          )}
        </Card>
      )}

      <div className="screen-grid screen-grid--two">
        <Card>
          <h2>{t("page.farmerDues")}</h2>
          {(receivables?.by_farmer || []).length === 0 ? <p>{t("page.noFarmerDues")}</p> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>{t("common.farmer")}</th><th>{t("common.village")}</th><th>{t("common.invoices")}</th><th>{t("common.outstanding")}</th></tr></thead>
                <tbody>{receivables.by_farmer.map((f) => <tr key={f.farmer_id}><td><strong>{f.farmer_name}</strong></td><td>{f.village}</td><td>{f.invoice_count}</td><td><strong>{fmt(f.outstanding_paise)}</strong></td></tr>)}</tbody>
              </table>
            </div>
          )}
        </Card>
        <Card>
          <h2>{t("page.villageDuesTitle")}</h2>
          {(receivables?.by_village || []).length === 0 ? <p>{t("page.noVillageDues")}</p> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>{t("common.village")}</th><th>{t("common.outstanding")}</th></tr></thead>
                <tbody>{receivables.by_village.map((v) => <tr key={v.village}><td>{v.village}</td><td><strong>{fmt(v.outstanding_paise)}</strong></td></tr>)}</tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      <Card>
        <div className="card-heading">
          <h2>{t("page.paymentHistory")}</h2>
          <div className="inline-controls" style={{ flexWrap: "wrap" }}>
            <Input label={t("common.village")} value={filters.village} onChange={(e) => setFilters({ ...filters, village: e.target.value })} />
            <Select label={t("common.method")} value={filters.method} onChange={(e) => setFilters({ ...filters, method: e.target.value })} options={[["", t("common.allMethods")], ["cash", tEnum(t, "cash")], ["upi", tEnum(t, "upi")], ["bank_transfer", tEnum(t, "bank_transfer")], ["online", tEnum(t, "online")]]} />
            <Input label={t("common.from")} type="date" value={filters.start_date} onChange={(e) => setFilters({ ...filters, start_date: e.target.value })} />
            <Input label={t("common.to")} type="date" value={filters.end_date} onChange={(e) => setFilters({ ...filters, end_date: e.target.value })} />
            <Button onClick={() => load(filters)}>{t("common.filter")}</Button>
          </div>
        </div>
        {loading ? <LoadingState /> : payments.length === 0 ? (
          <EmptyState title={t("page.noPayments")} description={t("page.noPaymentsSub")} />
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>{t("common.receipt")}</th><th>{t("common.invoice")}</th><th>{t("common.farmer")}</th><th>{t("common.village")}</th><th>{t("common.method")}</th><th>{t("common.amount")}</th><th>{t("common.status")}</th><th>{t("common.date")}</th><th></th></tr></thead>
              <tbody>
                {payments.map((p) => (
                  <tr key={p.id}>
                    <td><strong>{p.receipt_number}</strong></td><td>{p.invoice_number || p.bill_id.slice(0, 8)}</td>
                    <td>{p.farmer_name || "—"}</td><td>{p.village || "—"}</td><td>{tEnum(t, p.method)}</td>
                    <td>{fmt(p.amount_paise)}</td>
                    <td><StatusBadge tone={p.status === "completed" ? "success" : "warning"}>{p.status}</StatusBadge></td>
                    <td>{p.payment_date || String(p.paid_at || "").slice(0, 10)}</td>
                    <td>
                      <button className="link-button" onClick={() => openReceipt(p.id)}>{t("page.receiptPdf")}</button>
                      {canEdit && p.status === "pending" && (<>{" · "}<button className="link-button" onClick={() => verifyClaim(p.id)}>{t("page.verifyApprove")}</button>{" · "}<button className="link-button" onClick={() => rejectClaim(p.id)}>{t("common.reject")}</button></>)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
