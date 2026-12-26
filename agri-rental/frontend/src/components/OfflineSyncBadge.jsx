import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { CloudOff, RefreshCw, Wifi } from "lucide-react";

import { useAuth } from "../auth/AuthContext";
import { useToast } from "./Toast";
import {
  flushOfflineQueue,
  getOfflineQueue,
  subscribeOfflineQueue,
} from "../api/offlineQueue";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export default function OfflineSyncBadge() {
  const { token } = useAuth();
  const { notify } = useToast();
  const { t } = useTranslation();
  const [online, setOnline] = useState(
    typeof navigator !== "undefined" ? navigator.onLine : true,
  );
  const [pending, setPending] = useState(() => getOfflineQueue().length);
  const [syncing, setSyncing] = useState(false);

  async function syncNow() {
    if (!token || getOfflineQueue().length === 0) return;
    setSyncing(true);
    try {
      const result = await flushOfflineQueue({
        token,
        baseUrl: API_BASE_URL,
        onSynced: (count) => notify(t("sync.syncedNotice", { count })),
      });
      setPending(result.remaining);
    } finally {
      setSyncing(false);
    }
  }

  useEffect(() => {
    const unsub = subscribeOfflineQueue((items) => setPending(items.length));
    const onOnline = () => {
      setOnline(true);
      syncNow();
    };
    const onOffline = () => setOnline(false);
    const onQueued = () => notify(t("sync.queuedNotice"));

    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    window.addEventListener("dharti-offline-queued", onQueued);

    if (navigator.onLine && getOfflineQueue().length > 0 && token) {
      syncNow();
    }

    return () => {
      unsub();
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("dharti-offline-queued", onQueued);
    };
  }, [token]);

  if (online && pending === 0) {
    return (
      <span className="dh-sync-pill dh-sync-pill--online" title={t("sync.connectedTip")}>
        <Wifi size={14} aria-hidden="true" /> {t("sync.online")}
      </span>
    );
  }

  return (
    <button
      type="button"
      className={`dh-sync-pill ${online ? "dh-sync-pill--pending" : "dh-sync-pill--offline"}`}
      onClick={syncNow}
      disabled={!online || syncing}
      title={online ? t("sync.syncTip") : t("sync.offlineTip")}
    >
      {online ? <RefreshCw size={14} /> : <CloudOff size={14} />}
      <span>
        {syncing
          ? t("sync.syncing")
          : !online
            ? `${t("sync.offline")}${pending ? ` · ${pending} ${t("sync.saved")}` : ""}`
            : `${t("sync.sync")} ${pending}`}
      </span>
    </button>
  );
}
