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

export function getFarmerProfile(token) {
  return apiRequest("/api/v1/farmers/me/profile", { token });
}

export function updateFarmerProfile(token, payload) {
  return apiRequest("/api/v1/farmers/me/profile", {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function getFarmerFields(token) {
  return apiRequest("/api/v1/farmers/me/fields", { token });
}

export function getFarmerField(token, fieldId) {
  return apiRequest(`/api/v1/farmers/me/fields/${fieldId}`, { token });
}

export function updateFarmerField(token, fieldId, payload) {
  return apiRequest(`/api/v1/farmers/me/fields/${fieldId}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function deleteFarmerField(token, fieldId) {
  return apiRequest(`/api/v1/farmers/me/fields/${fieldId}`, {
    method: "DELETE",
    token,
  });
}
