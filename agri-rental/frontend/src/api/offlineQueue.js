const QUEUE_KEY = "dharti_offline_queue";
const NON_QUEUEABLE_PATHS = [
  "/api/v1/auth/",
  "/completion-photo",
  "/documents/farmers/",
  "/webhooks/",
  "/public/invoices/",
];

const listeners = new Set();

function emit() {
  const snapshot = getOfflineQueue();
  listeners.forEach((fn) => fn(snapshot));
}

export function subscribeOfflineQueue(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function getOfflineQueue() {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(QUEUE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveQueue(items) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(QUEUE_KEY, JSON.stringify(items));
  emit();
}

export function isQueueableRequest(path, method, body) {
  const verb = String(method || "GET").toUpperCase();
  if (!["POST", "PUT", "PATCH", "DELETE"].includes(verb)) return false;
  if (body instanceof FormData) return false;
  if (NON_QUEUEABLE_PATHS.some((prefix) => path.includes(prefix))) return false;
  return true;
}

export function enqueueOfflineRequest({ path, method, body }) {
  const items = getOfflineQueue();
  const entry = {
    id: `q-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    path,
    method: String(method || "POST").toUpperCase(),
    body: body || null,
    createdAt: new Date().toISOString(),
    attempts: 0,
    lastError: null,
  };
  saveQueue([...items, entry]);
  return entry;
}

export function removeOfflineRequest(id) {
  saveQueue(getOfflineQueue().filter((item) => item.id !== id));
}

export function clearOfflineQueue() {
  saveQueue([]);
}

let syncing = false;

export async function flushOfflineQueue({ token, baseUrl = "", onSynced } = {}) {
  if (syncing || typeof navigator !== "undefined" && !navigator.onLine) {
    return { synced: 0, failed: 0, remaining: getOfflineQueue().length };
  }
  const items = getOfflineQueue();
  if (items.length === 0) return { synced: 0, failed: 0, remaining: 0 };

  syncing = true;
  let synced = 0;
  let failed = 0;
  const remaining = [];

  try {
    for (const item of items) {
      const headers = {};
      if (token) headers.Authorization = `Bearer ${token}`;
      if (item.body) headers["Content-Type"] = "application/json";
      try {
        const res = await fetch(`${baseUrl}${item.path}`, {
          method: item.method,
          headers,
          body: item.body ? JSON.stringify(item.body) : undefined,
        });
        if (res.ok || res.status === 204 || res.status === 409) {
          // 2xx = saved to DB; 409 = already exists (avoid infinite retry loops)
          synced += 1;
        } else if (res.status >= 500) {
          remaining.push({ ...item, attempts: (item.attempts || 0) + 1, lastError: `Server ${res.status}` });
          failed += 1;
        } else {
          remaining.push({ ...item, attempts: (item.attempts || 0) + 1, lastError: `Rejected (${res.status})` });
          failed += 1;
        }
      } catch {
        // Still offline — keep remaining items untouched for next retry
        remaining.push({ ...item, attempts: (item.attempts || 0) + 1, lastError: "Network unavailable" });
        failed += 1;
      }
    }
    saveQueue(remaining);
    if (synced > 0 && typeof onSynced === "function") onSynced(synced);
    return { synced, failed, remaining: remaining.length };
  } finally {
    syncing = false;
  }
}
