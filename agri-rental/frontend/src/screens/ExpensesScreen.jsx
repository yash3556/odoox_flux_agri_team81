import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { createExpense, listExpenses, listMachines } from "../api";
import { useAuth } from "../auth/AuthContext";
import { formatMoney } from "../i18n/format";
import { tEnum } from "../i18n/helpers";
import { localToday } from "../utils/date";
import { Button, Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "../components/ui";
import { FormGrid, Input, Select } from "../components/forms";

const categories = ["fuel", "maintenance", "spare_parts", "salary", "loan_emi", "insurance", "office", "other"];

export default function ExpensesScreen() {
  const { token, user } = useAuth();
  const { t, i18n } = useTranslation();
  const fmt = (p) => formatMoney(p, { lang: i18n.language });
  const [expenses, setExpenses] = useState([]);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const canEdit = ["admin", "staff"].includes(user?.role);

  async function load() {
    setLoading(true); setError("");
    try {
      const [e, m] = await Promise.all([listExpenses(token), listMachines(token)]);
      setExpenses(e); setMachines(m);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, [token]);

  async function add(event) {
    event.preventDefault(); const el = event.currentTarget; setError(""); setNotice("");
    const f = new FormData(el);
    try {
      await createExpense(token, {
        category: f.get("category"), description: f.get("description"),
        amount_paise: Math.round(Number(f.get("amount")) * 100),
        expense_date: f.get("expense_date"), machine_id: f.get("machine_id") || null,
        vendor: f.get("vendor") || null, payment_method: f.get("payment_method"),
      });
      el.reset(); setNotice(t("page.saveExpense")); await load();
    } catch (err) { setError(err.message); }
  }

  const total = expenses.reduce((s, e) => s + Number(e.amount_paise || 0), 0);

  return (
    <>
      <PageHeader eyebrow={t("screens.expensesEyebrow")} title={t("screens.expensesTitle")} description={t("screens.expensesSub", { amount: fmt(total) })} />
      <ErrorBanner message={error} />
      {notice && <div className="success-banner">{notice}</div>}
      {canEdit && (
        <Card>
          <h2>{t("page.recordExpense")}</h2>
          <form onSubmit={add}>
            <FormGrid>
              <Select label={t("common.category")} name="category" options={categories.map((c) => [c, tEnum(t, c)])} />
              <Input label={t("common.description")} name="description" required />
              <Input label={t("page.amountRupees")} name="amount" type="number" min="1" step="0.01" required />
              <Input label={t("common.date")} name="expense_date" type="date" defaultValue={localToday()} required />
              <Select label={t("page.machineOptional")} name="machine_id" options={[["", t("common.general")], ...machines.map((m) => [m.id, `${m.code} · ${m.name}`])]} />
              <Input label={t("common.vendor")} name="vendor" />
              <Select label={t("common.method")} name="payment_method" options={[["cash", tEnum(t, "cash")], ["upi", tEnum(t, "upi")], ["bank_transfer", tEnum(t, "bank_transfer")]]} />
            </FormGrid>
            <Button>{t("page.saveExpense")}</Button>
          </form>
        </Card>
      )}
      <Card>
        <h2>{t("page.expenseLedger", { count: expenses.length })}</h2>
        {loading ? <LoadingState /> : expenses.length === 0 ? <EmptyState title={t("page.noExpenses")} description={t("page.noExpensesSub")} /> : (
          <div className="table-wrap">
            <table><thead><tr><th>{t("common.date")}</th><th>{t("common.category")}</th><th>{t("common.description")}</th><th>{t("common.vendor")}</th><th>{t("common.amount")}</th></tr></thead>
              <tbody>{expenses.map((e) => (
                <tr key={e.id}><td>{e.expense_date}</td><td>{tEnum(t, e.category)}</td><td>{e.description}</td><td>{e.vendor || "—"}</td><td><strong>{fmt(e.amount_paise)}</strong></td></tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
