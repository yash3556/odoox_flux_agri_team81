import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { adjustBill, fetchInvoiceHtml, generatePaymentLink, getBills, issueBill, revokePaymentLinks, sendPaymentReminder } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input } from "../components/forms";

export default function BillingScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language, decimals: 2 });
  const [bills, setBills] = useState([]);
  const [selected, setSelected] = useState(null);
  const [shareLink, setShareLink] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try { setBills(await getBills(token)); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function saveAdj(event) {
    event.preventDefault(); setError(""); setNotice("");
    const f = new FormData(event.currentTarget);
    try {
      await adjustBill(token, selected.id, {
        extra_charges_paise: Math.round(Number(f.get("extra") || 0) * 100),
        discount_paise: Math.round(Number(f.get("discount") || 0) * 100),
        tax_paise: Math.round(Number(f.get("tax") || 0) * 100),
        notes: f.get("notes") || null,
      });
      setNotice(t("page.saveAdjustment")); setSelected(null); await load();
    } catch (err) { setError(err.message); }
  }

  async function openReceipt(id) {
    try {
      const html = await fetchInvoiceHtml(token, id);
      const win = window.open("", "_blank");
      if (win) { win.document.write(html); win.document.close(); }
    } catch (err) { setError(err.message); }
  }

  async function remind(id) {
    setError(""); setNotice("");
    try { await sendPaymentReminder(token, id); setNotice(t("common.remind")); }
    catch (err) { setError(err.message); }
  }

  async function issue(id) {
    setError(""); setNotice("");
    try { await issueBill(token, id); setNotice(tEnum(t, "issued")); await load(); }
    catch (err) { setError(err.message); }
  }

  async function share(id) {
    setError(""); setNotice("");
    try {
      const link = await generatePaymentLink(token, id);
      setShareLink(link);
      setNotice(link.invoice_number);
    } catch (err) { setError(err.message); }
  }

  async function revoke(id) {
    setError(""); setNotice("");
    try { await revokePaymentLinks(token, id); setShareLink(null); setNotice(t("common.revoke")); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.billingEyebrow")} title={t("screens.billingTitle")} description={t("screens.billingSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}
      {shareLink && (
        <Card>
          <div className="card-heading">
            <div>
              <h3>{t("page.shareableLink", { num: shareLink.invoice_number })}</h3>
              <p><a href={shareLink.url} target="_blank" rel="noreferrer">{shareLink.url}</a></p>
              <small>{String(shareLink.expires_at).slice(0, 16).replace("T", " ")} UTC</small>
            </div>
            <div className="inline-controls">
              {shareLink.whatsapp_url && <a className="text-link" href={shareLink.whatsapp_url} target="_blank" rel="noreferrer">{t("page.whatsappShare")}</a>}
              <button type="button" className="link-button" onClick={() => setShareLink(null)}>{t("common.close")}</button>
            </div>
          </div>
        </Card>
      )}

      <Card>
        {loading ? <LoadingState /> : bills.length === 0 ? (
          <EmptyState title={t("page.noInvoices")} description={t("page.noInvoicesSub")} action={<Link className="text-link" to="/app/jobs">{t("page.openJobs")}</Link>} />
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>{t("common.invoice")}</th><th>{t("common.service")}</th><th>{t("common.total")}</th><th>{t("common.paid")}</th><th>{t("common.balance")}</th><th>{t("common.status")}</th><th>{t("common.actions")}</th></tr></thead>
              <tbody>
                {bills.map((b) => (
                  <tr key={b.id}>
                    <td><strong>{b.invoice_number || b.id.slice(0, 8)}</strong></td>
                    <td>{tEnum(t, b.rental_type)}</td>
                    <td>{fmt(b.amount_paise)}</td>
                    <td>{fmt(b.paid_paise)}</td>
                    <td><strong>{fmt(b.balance_paise)}</strong></td>
                    <td><StatusBadge tone={b.status === "paid" ? "success" : "warning"}>{b.status}</StatusBadge></td>
                    <td>
                      <button className="link-button" onClick={() => openReceipt(b.id)}>{t("common.pdfPrint")}</button>
                      {canEdit && b.status === "draft" && (<> {" · "}<button className="link-button" onClick={() => issue(b.id)}>{t("common.issue")}</button></>)}
                      {canEdit && b.status !== "draft" && b.status !== "cancelled" && (
                        <> {" · "}<button className="link-button" onClick={() => share(b.id)}>{t("page.paymentLink")}</button>{" · "}<button className="link-button" onClick={() => revoke(b.id)}>{t("common.revoke")}</button></>
                      )}
                      {canEdit && b.status !== "paid" && b.status !== "cancelled" && (
                        <> {" · "}<button className="link-button" onClick={() => setSelected(b)}>{t("common.adjust")}</button>{" · "}<button className="link-button" onClick={() => remind(b.id)}>{t("common.remind")}</button></>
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
        <Card>
          <h2>{t("page.adjustInvoice", { num: selected.invoice_number || selected.id.slice(0, 8) })}</h2>
          <p>{t("common.subtotal")}: {fmt(selected.subtotal_paise ?? selected.amount_paise)}</p>
          <form onSubmit={saveAdj}>
            <FormGrid>
              <Input label={t("page.extraCharges")} name="extra" type="number" min="0" step="0.01" defaultValue={(selected.extra_charges_paise || 0) / 100} />
              <Input label={t("page.discount")} name="discount" type="number" min="0" step="0.01" defaultValue={(selected.discount_paise || 0) / 100} />
              <Input label={t("page.tax")} name="tax" type="number" min="0" step="0.01" defaultValue={(selected.tax_paise || 0) / 100} />
              <Input label={t("common.notes")} name="notes" defaultValue={selected.notes || ""} />
            </FormGrid>
            <div className="inline-controls">
              <Button>{t("page.saveAdjustment")}</Button>
              <button type="button" className="link-button" onClick={() => setSelected(null)}>{t("common.cancel")}</button>
            </div>
          </form>
        </Card>
      )}
    </>
  );
}
