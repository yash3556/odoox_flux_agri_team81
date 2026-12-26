import { apiRequest } from "./client";

export function getFuelRefills(token, options = {}) {
  const params = new URLSearchParams();
  if (options.machineId) params.set("machine_id", options.machineId);
  if (options.jobId) params.set("job_id", options.jobId);
  const query = params.size ? `?${params}` : "";
  return apiRequest(`/api/v1/fuel/refills${query}`, { token });
}

export function recordFuelRefill(token, payload) {
  return apiRequest("/api/v1/fuel/refills", {
    method: "POST",
    token,
    body: payload,
  });
}
