import { useEffect, useState } from "react";

import { listTravelTimes } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { Card, ErrorBanner, LoadingState } from "../ui";

export default function TravelPanel() {
  const { token } = useAuth();
  const [times, setTimes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    listTravelTimes(token)
      .then((data) => active && setTimes(data))
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <Card>
      <h2>Directed village travel times</h2>
      <p>Each direction is configured separately. Same-village travel is zero.</p>
      <ErrorBanner message={error} />
      {loading ? <LoadingState /> : times.map((item) => (
        <div className="list-row" key={`${item.from_village}-${item.to_village}`}>
          <div><strong>{item.from_village} → {item.to_village}</strong></div>
          <span>{item.travel_minutes} minutes</span>
        </div>
      ))}
    </Card>
  );
}
