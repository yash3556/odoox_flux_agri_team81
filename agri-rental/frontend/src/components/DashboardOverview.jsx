import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { getBookings, getQueue } from "../api";
import { Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "./ui";

export default function DashboardOverview() {
  const { token } = useAuth();
  const [bookings, setBookings] = useState([]);
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [bookingData, queueData] = await Promise.all([
          getBookings(token, { pageSize: 20 }),
          getQueue(token),
        ]);
        if (active) {
          setBookings(bookingData);
          setQueue(queueData);
        }
      } catch (requestError) {
        if (active) setError(requestError.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [token]);

  const incomplete = bookings.filter(
    (item) => item.status === "needs_information",
  ).length;

  return (
    <>
      <PageHeader
        eyebrow="Operations overview"
        title="Good morning"
        description="A live view of current booking intake and scheduling queue."
      />
      <ErrorBanner message={error} />
      {loading ? (
        <LoadingState label="Loading operations..." />
      ) : (
        <>
          <div className="summary-grid">
            <Card><small>Booking requests</small><strong>{bookings.length}</strong></Card>
            <Card><small>Incomplete requests</small><strong>{incomplete}</strong></Card>
            <Card><small>Ready queue</small><strong>{queue.length}</strong></Card>
          </div>
          <Card>
            <div className="card-heading">
              <div><h2>Ready booking queue</h2><p>FCFS order from the backend.</p></div>
              <Link className="text-link" to="/app/scheduling">Open scheduling</Link>
            </div>
            {queue.length === 0 ? (
              <EmptyState title="Queue is clear" description="No ready requests returned." />
            ) : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Position</th><th>Farmer</th><th>Machine</th><th>Date</th></tr></thead>
                  <tbody>
                    {queue.slice(0, 8).map((entry) => (
                      <tr key={entry.request.id}>
                        <td>{entry.position}</td>
                        <td>{entry.request.contact_name || "Contact missing"}</td>
                        <td>{entry.request.rental_type || "Not set"}</td>
                        <td>{entry.request.requested_date || "Not set"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}
    </>
  );
}
