import { apiRequest } from "./client";

export function getFarmerLookup(token, mobile) {
  return apiRequest(
    `/api/v1/farmers/lookup?mobile=${encodeURIComponent(mobile)}`,
    { token },
  );
}

export function createFarmer(token, payload) {
  return apiRequest("/api/v1/farmers", {
    method: "POST",
    token,
    body: payload,
  });
}

export function createField(token, farmerId, payload) {
  return apiRequest(`/api/v1/farmers/${farmerId}/fields`, {
    method: "POST",
    token,
    body: payload,
  });
}

export function getFarmerDashboard(token) {
  return apiRequest("/api/v1/farmers/me/dashboard", { token });
}

export function createFarmerField(token, payload) {
  return apiRequest("/api/v1/farmers/me/fields", {
    method: "POST",
    token,
    body: payload,
  });
}
