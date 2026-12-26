import { useState } from "react";
import { useTranslation } from "react-i18next";
import { CreditCard, ReceiptText, Tractor } from "lucide-react";

import { fetchMyInvoiceHtml, submitMyPaymentClaim } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { tEnum } from "../../i18n/helpers";
import { bookingRentalTypeByMachineType, formatMoney } from "./FarmerDashboardUtils";
import { EmptyState, SectionHeading } from "./FarmerDashboardUi";

export default function FarmerDashboardActions({ view, busy, onSubmit, scrollTo }) {
  const { token } = useAuth();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [payingBill, setPayingBill] = useState(null);
  const [billMsg, setBillMsg] = useState("");
  const [billError, setBillError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function openBill(billId) {
    setBillError("");
    try {
      const html = await fetchMyInvoiceHtml(token, billId);
      const win = window.open("", "_blank");
      if (win) { win.document.write(html); win.document.close(); }
    } catch (err) { setBillError(err.message); }
  }

  async function submitClaim(event) {
    event.preventDefault();
    setSubmitting(true); setBillError(""); setBillMsg("");
    const f = new FormData(event.currentTarget);
    try {
      const res = await submitMyPaymentClaim(token, payingBill.id, {
        amount_paise: Math.round(Number(f.get("amount")) * 100),
        method: f.get("method"),
        reference_number: f.get("reference"),
        notes: f.get("notes") || null,
      });
      setBillMsg(res.message || t("farmer.submitForVerify"));
      setPayingBill(null);
    } catch (err) { setBillError(err.message); }
    finally { setSubmitting(false); }
  }

  return (
    <>
      <section className="farmer-panel farmer-machinery" id="machinery">
        <SectionHeading eyebrow={t("farmer.availableEquipment")} title={t("nav.machinery")} />
        {view.machines.length === 0 ? (
          <EmptyState icon={Tractor} title={t("farmer.noMachinery")} description={t("farmer.noMachinerySub")} />
        ) : (
          <div className="farmer-machinery-grid">
            {view.machines.map((machine) => (
              <article key={machine.id}>
                <span><Tractor size={24} /></span>
                <div>
                  <strong>{machine.name}</strong>
                  <p>{tEnum(t, machine.machine_type)}</p>
                </div>
                <button type="button" onClick={() => scrollTo("book-machinery")}>{t("farmer.book")}</button>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="farmer-panel farmer-book-form" id="book-machinery">
        <SectionHeading eyebrow={t("farmer.newRequest")} title={t("farmer.bookMachinery")} />
        <form onSubmit={onSubmit}>
          <label>
            {t("nav.machinery")}
            <select name="rental_type" required>
              <option value="">{t("farmer.selectMachinery")}</option>
              {view.machines.map((machine) => (
                <option value={bookingRentalTypeByMachineType[machine.machine_type] || machine.machine_type} key={machine.id}>
                  {machine.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t("farmer.field")}
            <select name="field_id">
              <option value="">{t("farmer.noFieldSelected")}</option>
              {view.fields.map((field) => <option value={field.id} key={field.id}>{field.name}</option>)}
            </select>
          </label>
          <label>{t("page.requestedDate")}<input name="requested_date" type="date" required /></label>
          <label>{t("common.area")}<input name="reported_area_value" type="number" min="0.01" step="0.01" /></label>
          <label>{t("page.areaUnit")}<select name="reported_area_unit"><option value="acre">{tEnum(t, "acre")}</option><option value="bigha">{tEnum(t, "bigha")}</option></select></label>
          <label>{t("common.crop")}<input name="crop" /></label>
          <label className="farmer-book-form__notes">{t("common.notes")}<textarea name="notes" /></label>
          <button type="submit" disabled={busy}>{busy ? t("farmer.submitting") : t("farmer.submitRequest")}</button>
        </form>
      </section>

      <section className="farmer-dashboard__grid">
        <div className="farmer-panel" id="billing">
          <SectionHeading eyebrow={t("farmer.charges")} title={t("farmer.billing")} />
          {billError && <p className="farmer-state--error">{billError}</p>}
          {billMsg && <div className="success-banner">{billMsg}</div>}
          {view.bills.length === 0 ? (
            <EmptyState icon={ReceiptText} title={t("farmer.noBills")} description={t("farmer.noBillsSub")} />
          ) : (
            <div className="farmer-bill-list">
              {view.bills.slice(0, 6).map((bill) => {
                const bal = bill.balance_paise ?? Math.max(0, (bill.amount_paise || 0) - (bill.paid_paise || 0));
                return (
                  <article key={bill.id} style={{ flexWrap: "wrap", gap: 10 }}>
                    <span><CreditCard size={18} /></span>
                    <div style={{ flex: 1 }}>
                      <strong>{formatMoney(bill.amount_paise, lang)} {bill.invoice_number ? `· ${bill.invoice_number}` : ""}</strong>
                      <p>{tEnum(t, bill.rental_type)} · {t("common.due")} {formatMoney(bal, lang)}</p>
                    </div>
                    <span>{tEnum(t, bill.status)}</span>
                    <div style={{ display: "flex", gap: 8 }}>
                      <button type="button" className="farmer-link-button" onClick={() => openBill(bill.id)}>{t("farmer.viewPdf")}</button>
                      {bill.status !== "paid" && bill.status !== "cancelled" && bal > 0 && (
                        <button type="button" className="farmer-link-button" onClick={() => { setPayingBill(bill); setBillError(""); setBillMsg(""); }}>
                          {t("farmer.paySubmitUtr")}
                        </button>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
          {payingBill && (
            <form onSubmit={submitClaim} style={{ marginTop: 14, display: "grid", gap: 8 }}>
              <strong>{t("farmer.submitRefFor", { inv: payingBill.invoice_number || payingBill.id.slice(0, 8) })}</strong>
              <p className="hint">{t("farmer.submitRefHint")}</p>
              <label>{t("common.method")}<select name="method"><option value="upi">{tEnum(t, "upi")}</option><option value="bank_transfer">{tEnum(t, "bank_transfer")}</option></select></label>
              <label>{t("page.amountRupees")}<input name="amount" type="number" min="1" step="0.01" defaultValue={((payingBill.balance_paise ?? payingBill.amount_paise) / 100).toFixed(2)} required /></label>
              <label>{t("farmer.utrLabel")}<input name="reference" minLength={4} required /></label>
              <label>{t("farmer.notesOptional")}<input name="notes" /></label>
              <div style={{ display: "flex", gap: 10 }}>
                <button type="submit" disabled={submitting}>{submitting ? t("farmer.submitting") : t("farmer.submitForVerify")}</button>
                <button type="button" className="farmer-link-button" onClick={() => setPayingBill(null)}>{t("common.cancel")}</button>
              </div>
            </form>
          )}
        </div>
        <div className="farmer-panel" id="help">
          <SectionHeading eyebrow={t("farmer.support")} title={t("farmer.helpSupport")} />
          <div className="farmer-help-card">
            <strong>{t("farmer.needHelp")}</strong>
            <p>{t("farmer.needHelpSub")}</p>
            <span>{t("farmer.supportNotCfg")}</span>
          </div>
        </div>
      </section>
    </>
  );
}
