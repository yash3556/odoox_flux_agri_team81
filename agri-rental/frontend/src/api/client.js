import { enqueueOfflineRequest, isQueueableRequest } from "./offlineQueue";
import { translateApiError } from "../i18n/errorMessages";
import i18n from "../i18n";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function parseResponse(response) {
  if (
    response.status === 204 ||
    response.status === 205 ||
    response.headers.get("content-length") === "0"
  ) {
    return null;
  }
  const contentType = response.headers.get("content-type") || "";
  let body = null;
  if (contentType.includes("application/json")) {
    try {
      body = await response.json();
    } catch (err) {
      if (response.ok && err instanceof SyntaxError) return null;
      throw err;
    }
  } else {
    body = await response.text();
  }
  if (!response.ok) {
    const error = new Error(translateApiError(body, response.status));
    error.status = response.status;
    error.code = body?.detail?.code;
    error.rawDetail = body?.detail;
    if (response.status === 401 && typeof window !== "undefined") {
      window.dispatchEvent(new Event("dharti-auth-expired"));
    }
    throw error;
  }
  return body;
}

export async function apiRequest(path, options = {}) {
  const { token, headers, body, ...requestOptions } = options;
  const method = (requestOptions.method || "GET").toUpperCase();
  const requestHeaders = { ...(headers || {}) };
  if (token) requestHeaders.Authorization = `Bearer ${token}`;
  if (body && !(body instanceof FormData)) {
    requestHeaders["Content-Type"] = "application/json";
  }

  const canQueue = isQueueableRequest(path, method, body);
  if (canQueue && typeof navigator !== "undefined" && navigator.onLine === false) {
    const queued = enqueueOfflineRequest({ path, method, body });
    if (typeof window !== "undefined") {
      window.dispatchEvent(new CustomEvent("dharti-offline-queued", { detail: queued }));
    }
    return { _offlineQueued: true, id: queued.id, message: i18n.t("sync.queuedNotice") };
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...requestOptions,
      method,
      body: body && !(body instanceof FormData) ? JSON.stringify(body) : body,
      headers: requestHeaders,
    });
    return parseResponse(response);
  } catch (err) {
    if (canQueue && err instanceof TypeError) {
      const queued = enqueueOfflineRequest({ path, method, body });
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("dharti-offline-queued", { detail: queued }));
      }
      return { _offlineQueued: true, id: queued.id, message: i18n.t("sync.queuedNotice") };
    }
    throw err;
  }
}
