import { apiRequest } from "./client";

export function getBills(token, farmerId) {
  const query = farmerId ? `?farmer_id=${farmerId}` : "";
  return apiRequest(`/api/v1/billing/bills${query}`, { token });
}

export function getBill(token, billId) {
  return apiRequest(`/api/v1/billing/bills/${billId}`, { token });
}
