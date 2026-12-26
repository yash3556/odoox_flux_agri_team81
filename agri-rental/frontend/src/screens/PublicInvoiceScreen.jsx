import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";

import {
  createPublicPaymentOrder,
  fetchPublicInvoiceHtml,
  getPublicInvoice,
  verifyPublicPayment,
} from "../api";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { Button, Card, ErrorBanner, LoadingState, StatusBadge } from "../components/ui";
import Logo from "../components/Logo";
import { LanguagePicker, ThemeToggle } from "../components/ThemeControls";

function loadRazorpayScript() {
  return new Promise((resolve) => {
    if (window.Razorpay) { resolve(true); return; }
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

export default function PublicInvoiceScreen() {
  const { token } = useParams();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language, decimals: 2 });
  const [data, setData] = useState(null);
  const [payRupees, setPayRupees] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const res = await getPublicInvoice(token);
      setData(res);
      setPayRupees(((res.invoice.balance_paise || 0) / 100).toFixed(2));
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function downloadPdf() {
    try {
      const html = await fetchPublicInvoiceHtml(token);
      const win = window.open("", "_blank");
      if (win) { win.document.write(html); win.document.close(); }
    } catch (err) { setError(err.message); }
  }

  async function payNow(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    const amountPaise = Math.round(Number(payRupees) * 100);
    try {
      const order = await createPublicPaymentOrder(token, amountPaise);
      const loaded = await loadRazorpayScript();
      if (!loaded) throw new Error(t("validation.razorpayLoadFailed"));
      const rzp = new window.Razorpay({
        key: order.key_id, amount: order.amount_paise, currency: order.currency,
        name: t("appName"), description: t("invoice.title", { num: data.invoice.invoice_number }),
        order_id: order.order_id,
        handler: async (resp) => {
          try {
            const verified = await verifyPublicPayment(token, {
              razorpay_order_id: resp.razorpay_order_id, razorpay_payment_id: resp.razorpay_payment_id,
              razorpay_signature: resp.razorpay_signature, amount_paise: amountPaise,
            });
            setNotice(verified.receipt_number);
            await load();
          } catch (verifyErr) { setError(verifyErr.message); }
        },
        prefill: { name: data.farmer_name },
        theme: { color: "#232B4D" },
      });
      rzp.open();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  if (loading) return <main className="login-page"><LoadingState /></main>;

  const inv = data?.invoice;
  return (
    <main className="public-invoice-page" style={{ maxWidth: 680, margin: "24px auto", padding: "16px" }}>
      <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginBottom: 12 }}>
        <LanguagePicker /><ThemeToggle compact />
      </div>
      <Card>
        <div className="card-heading">
          <div>
            <Logo size={34} showText subtitle="Agri Rentals" />
            <h1 style={{ marginTop: 12 }}>{t("invoice.title", { num: inv?.invoice_number || "" })}</h1>
            {data && <p>{data.farmer_name}{data.village ? ` · ${data.village}` : ""}</p>}
          </div>
          {inv && <StatusBadge tone={inv.status === "paid" ? "success" : "warning"}>{inv.status}</StatusBadge>}
        </div>
        <ErrorBanner message={error} />
        {notice && <div className="success-banner">{notice}</div>}

        {inv && (
          <>
            <dl className="job-details">
              <div><dt>{t("common.service")}</dt><dd>{tEnum(t, inv.rental_type)}</dd></div>
              <div><dt>{t("common.rate")}</dt><dd>{fmt(inv.rate_paise)} / {tEnum(t, inv.rate_basis)}</dd></div>
              <div><dt>{t("common.quantity")}</dt><dd>{inv.meter_hours ?? inv.actual_area_acres ?? 1}</dd></div>
              <div><dt>{t("common.machines")}</dt><dd>{(data.machines || []).join(", ") || "—"}</dd></div>
            </dl>
            <div className="summary-grid">
              <Card><small>{t("common.totalAmount")}</small><strong>{fmt(inv.amount_paise)}</strong></Card>
              <Card><small>{t("common.paid")}</small><strong>{fmt(inv.paid_paise)}</strong></Card>
              <Card><small>{t("common.balanceDue")}</small><strong>{fmt(inv.balance_paise)}</strong></Card>
            </div>

            {inv.balance_paise > 0 && inv.status !== "draft" && inv.status !== "cancelled" && (
              data.gateway_configured ? (
                <form onSubmit={payNow} className="inline-controls" style={{ flexWrap: "wrap", alignItems: "end", marginBottom: 16 }}>
                  <label>
                    {t("invoice.amountToPay")}
                    <input type="number" step="0.01" min="1" max={(inv.balance_paise / 100).toFixed(2)} value={payRupees} onChange={(e) => setPayRupees(e.target.value)} required />
                  </label>
                  <Button disabled={busy}>{busy ? t("invoice.openingCheckout") : t("invoice.payNow")}</Button>
                </form>
              ) : (
                <div className="notice-banner" style={{ marginBottom: 16 }}>{t("invoice.gatewayNotCfg")}</div>
              )
            )}

            <Button type="button" onClick={downloadPdf}>{t("invoice.downloadPdf")}</Button>

            {(data.payments || []).length > 0 && (
              <div style={{ marginTop: 18 }}>
                <h3>{t("invoice.verifiedPayments")}</h3>
                {data.payments.map((p) => (
                  <div className="list-row" key={p.receipt_number}>
                    <div><strong>{p.receipt_number}</strong><p>{p.payment_date} · {tEnum(t, p.method)}</p></div>
                    <strong>{fmt(p.amount_paise)}</strong>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </Card>
    </main>
  );
}
