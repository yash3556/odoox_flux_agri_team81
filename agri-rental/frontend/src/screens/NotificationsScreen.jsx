import { useEffect, useState } from "react";

import { getNotifications } from "../api";
import { useAuth } from "../auth/AuthContext";
import { Card, ErrorBanner, LoadingState, PageHeader, StatusBadge } from "../components/ui";

export default function NotificationsScreen() {
  const { token } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getNotifications(token)
      .then((data) => active && setNotifications(data))
      .catch((requestError) => active && setError(requestError.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <>
      <PageHeader
        eyebrow="Communication"
        title="Notification previews"
        description="Hindi message and WhatsApp click-to-chat previews only."
      />
      <div className="notice-banner">
        These previews are not delivery confirmations. No WhatsApp send is performed.
      </div>
      <ErrorBanner message={error} />
      <Card>
        {loading ? <LoadingState /> : notifications.length === 0 ? (
          <p>No notification previews returned.</p>
        ) : notifications.map((item) => (
          <div className="notification-row" key={item.id}>
            <div>
              <strong>{item.event_type}</strong>
              <p>{item.message}</p>
              {item.whatsapp_url && <a href={item.whatsapp_url} target="_blank" rel="noreferrer">Open WhatsApp link</a>}
            </div>
            <StatusBadge tone={item.delivery_status === "ready_for_preview" ? "success" : "warning"}>
              {item.delivery_status}
            </StatusBadge>
          </div>
        ))}
      </Card>
    </>
  );
}
