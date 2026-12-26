import { apiRequest } from "./client";

export function createJob(token, reservationId) {
  return apiRequest("/api/v1/jobs", {
    method: "POST",
    token,
    body: { reservation_id: reservationId },
  });
}

export function getJobs(token, status) {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return apiRequest(`/api/v1/jobs${query}`, { token });
}

export function getOperatorJobs(token, operatorId, day) {
  const query = day ? `?day=${day}` : "";
  return apiRequest(`/api/v1/jobs/operator/${operatorId}${query}`, { token });
}

export function startJob(token, jobId, startHourMeter) {
  return apiRequest(`/api/v1/jobs/${jobId}/start`, {
    method: "PATCH",
    token,
    body: { start_hour_meter: startHourMeter },
  });
}

export function recordReadings(token, jobId, payload) {
  return apiRequest(`/api/v1/jobs/${jobId}/readings`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function uploadCompletionPhoto(token, jobId, file) {
  const form = new FormData();
  form.append("file", file);
  return apiRequest(`/api/v1/jobs/${jobId}/completion-photo`, {
    method: "POST",
    token,
    body: form,
  });
}

export function confirmFarmer(token, jobId, payload) {
  return apiRequest(`/api/v1/jobs/${jobId}/farmer-confirmation`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function completeJob(token, jobId) {
  return apiRequest(`/api/v1/jobs/${jobId}/complete`, {
    method: "POST",
    token,
  });
}
