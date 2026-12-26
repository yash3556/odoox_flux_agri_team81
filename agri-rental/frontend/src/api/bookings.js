import { apiRequest } from "./client";

export function getBookings(token, options = {}) {
  const params = new URLSearchParams({
    page: String(options.page || 1),
    page_size: String(options.pageSize || 50),
  });
  if (options.farmerId) params.set("farmer_id", options.farmerId);
  if (options.groupId) params.set("group_booking_id", options.groupId);
  return apiRequest(`/api/v1/booking-requests?${params}`, { token });
}

export function createBooking(token, payload) {
  return apiRequest("/api/v1/booking-requests", {
    method: "POST",
    token,
    body: payload,
  });
}

export function createFarmerBooking(token, payload) {
  return apiRequest("/api/v1/booking-requests/me", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateBooking(token, requestId, payload) {
  return apiRequest(`/api/v1/booking-requests/${requestId}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function getNotifications(token, options = {}) {
  const params = new URLSearchParams({
    page: String(options.page || 1),
    page_size: String(options.pageSize || 50),
  });
  if (options.deliveryStatus) {
    params.set("delivery_status", options.deliveryStatus);
  }
  return apiRequest(`/api/v1/notifications/outbox?${params}`, { token });
}
