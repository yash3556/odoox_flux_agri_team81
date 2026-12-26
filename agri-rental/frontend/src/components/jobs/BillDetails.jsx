import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { getBill } from "../../api";
import { formatMoney } from "../../i18n/format";
import { tEnum } from "../../i18n/helpers";
import { ErrorBanner, LoadingState, StatusBadge } from "../ui";

export default function BillDetails({ token, billId }) {
  const { t, i18n } = useTranslation();
  const [bill, setBill] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getBill(token, billId)
      .then((data) => active && setBill(data))
      .catch((requestError) => active && setError(requestError.message));
    return () => { active = false; };
  }, [token, billId]);

  if (error) return <ErrorBanner message={error} />;
  if (!bill) return <LoadingState label={t("subpanels.loadingBill")} />;
  const fmt = (p) => formatMoney(p, { lang: i18n.language, decimals: 2 });

  return (
    <div className="bill-summary">
      <h3>{t("invoice.title", { num: bill.invoice_number || bill.id.slice(0, 8) })}</h3>
      <p>{t("common.rate")}: {fmt(bill.rate_paise)} · {tEnum(t, bill.rate_basis)}</p>
      {bill.actual_area_acres != null && <p>{t("subpanels.actualAreaLine", { value: bill.actual_area_acres })}</p>}
      {bill.meter_hours != null && <p>{t("subpanels.meterHoursLine", { value: bill.meter_hours })}</p>}
      <strong>{fmt(bill.amount_paise)}</strong>{" "}
      <StatusBadge tone={bill.status === "paid" ? "success" : "warning"}>{bill.status}</StatusBadge>{" "}
      <Link className="text-link" to="/app/billing">{t("subpanels.manageInvoice")}</Link>
    </div>
  );
}
