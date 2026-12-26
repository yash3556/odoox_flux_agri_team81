import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createLoan, listLoans, listMachines, payLoanEmi } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { localToday } from "../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

export default function LoansScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [loans, setLoans] = useState([]);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [l, m] = await Promise.all([listLoans(token), listMachines(token)]);
      setLoans(l); setMachines(m);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function add(e) {
    e.preventDefault(); const el = e.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await createLoan(token, {
        lender_name: f.get("lender_name"), machine_id: f.get("machine_id") || null,
        principal_paise: Math.round(Number(f.get("principal")) * 100),
        annual_interest_rate: Number(f.get("rate")), tenure_months: Number(f.get("tenure")),
        start_date: f.get("start_date"),
      });
      el.reset(); setNotice(t("page.createLoan")); await load();
    } catch (err) { setError(err.message); }
  }

  async function payEmi(id) {
    setError(""); setNotice("");
    try { await payLoanEmi(token, id); setNotice(t("page.payNextEmi")); await load(); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow={t("screens.loansEyebrow")} title={t("screens.loansTitle")} description={t("screens.loansSub")} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}
      {canEdit && (
        <Card>
          <h2>{t("page.addLoan")}</h2>
          <form onSubmit={add}>
            <FormGrid>
              <Input label={t("page.lenderBank")} name="lender_name" required />
              <Select label={t("page.machineOptional")} name="machine_id" options={[["", t("common.general")], ...machines.map((m) => [m.id, `${m.code} · ${m.name}`])]} />
              <Input label={t("page.principalRupees")} name="principal" type="number" min="1000" required />
              <Input label={t("page.interestRate")} name="rate" type="number" step="0.1" min="0" defaultValue="9.5" required />
              <Input label={t("page.tenureMonths")} name="tenure" type="number" min="1" defaultValue="36" required />
              <Input label={t("page.startDate")} name="start_date" type="date" defaultValue={localToday()} required />
            </FormGrid>
            <Button>{t("page.createLoan")}</Button>
          </form>
        </Card>
      )}
      <Card>
        <h2>{t("page.loansCount", { count: loans.length })}</h2>
        {loading ? <LoadingState /> : loans.length === 0 ? <EmptyState title={t("page.noLoans")} description={t("page.noLoansSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.lender")}</th><th>{t("common.principal")}</th><th>EMI</th><th>{t("page.paidTotal")}</th><th>{t("common.remaining")}</th><th>{t("common.status")}</th><th>{t("common.action")}</th></tr></thead>
              <tbody>{loans.map((l) => (
                <tr key={l.id}>
                  <td><strong>{l.lender_name}</strong></td><td>{fmt(l.principal_paise)}</td><td>{fmt(l.emi_amount_paise)}</td>
                  <td>{l.paid_emis} / {l.tenure_months}</td><td><strong>{fmt(l.remaining_balance_paise)}</strong></td>
                  <td><StatusBadge tone={l.status === "closed" ? "success" : "warning"}>{l.status}</StatusBadge></td>
                  <td>{canEdit && l.status === "active" && <button className="link-button" onClick={() => payEmi(l.id)}>{t("page.payNextEmi")}</button>}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
