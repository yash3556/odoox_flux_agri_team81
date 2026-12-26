import { useEffect, useState } from "react";

import { getBill } from "../../api";
import { ErrorBanner, LoadingState, StatusBadge } from "../ui";

export default function BillDetails({ token, billId }) {
  const [bill, setBill] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getBill(token, billId)
      .then((data) => active && setBill(data))
      .catch((requestError) => active && setError(requestError.message));
    return () => {
      active = false;
    };
  }, [token, billId]);

  if (error) return <ErrorBanner message={error} />;
  if (!bill) return <LoadingState label="Loading bill..." />;
  return (
    <div className="bill-summary">
      <h3>Generated bill</h3>
      <p>Rate: ₹{(bill.rate_paise / 100).toFixed(2)} · {bill.rate_basis}</p>
      {bill.actual_area_acres != null && <p>Actual area: {bill.actual_area_acres} acres</p>}
      {bill.meter_hours != null && <p>Meter hours: {bill.meter_hours}</p>}
      <strong>₹{(bill.amount_paise / 100).toFixed(2)}</strong>
      <StatusBadge tone={bill.status === "paid" ? "success" : "warning"}>
        {bill.status}
      </StatusBadge>
    </div>
  );
}
