import { useEffect, useState } from "react";

import { getBills } from "../api";
import { useAuth } from "../auth/AuthContext";
import { Card, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";

export default function BillingScreen() {
  const { token } = useAuth();
  const [bills, setBills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getBills(token)
      .then((data) => active && setBills(data))
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <>
      <PageHeader
        eyebrow="Billing"
        title="Invoice history"
        description="Current backend provides generated bills and status, not payment recording."
      />
      <div className="notice-banner">
        Payment recording, partial payment and outstanding dues are unavailable.
      </div>
      <ErrorBanner message={error} />
      <Card>
        {loading ? <LoadingState /> : bills.length === 0 ? (
          <p>No bills returned.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Bill</th><th>Machine</th><th>Rate basis</th><th>Amount</th><th>Status</th></tr></thead>
              <tbody>
                {bills.map((bill) => (
                  <tr key={bill.id}>
                    <td>{bill.id}</td>
                    <td>{bill.rental_type}</td>
                    <td>{bill.rate_basis}</td>
                    <td>₹{(bill.amount_paise / 100).toFixed(2)}</td>
                    <td><StatusBadge tone={bill.status === "paid" ? "success" : "warning"}>{bill.status}</StatusBadge></td>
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
