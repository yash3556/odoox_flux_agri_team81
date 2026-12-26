const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(
  /\/$/,
  "",
);

function errorMessage(body, status) {
  if (typeof body === "object" && body?.detail?.message) {
    return body.detail.message;
  }
  if (typeof body === "object" && body?.detail) {
    return String(body.detail);
  }
  return `Request failed (${status})`;
}

async function parseResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("application/json")
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    const error = new Error(errorMessage(body, response.status));
    error.status = response.status;
    error.code = body?.detail?.code;
    if (response.status === 401 && typeof window !== "undefined") {
      window.dispatchEvent(new Event("dharti-auth-expired"));
    }
    throw error;
  }
  return body;
}

export async function apiRequest(path, options = {}) {
  const { token, headers, body, ...requestOptions } = options;
  const requestHeaders = { ...(headers || {}) };
  if (token) requestHeaders.Authorization = `Bearer ${token}`;
  if (body && !(body instanceof FormData)) {
    requestHeaders["Content-Type"] = "application/json";
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...requestOptions,
    body: body && !(body instanceof FormData) ? JSON.stringify(body) : body,
    headers: requestHeaders,
  });
  return parseResponse(response);
}
