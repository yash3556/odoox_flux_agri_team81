import { apiRequest } from "./client";

export function getQueue(token, requestedDate) {
  const params = requestedDate ? `?requested_date=${requestedDate}` : "";
  return apiRequest(`/api/v1/scheduling/queue${params}`, { token });
}

export function overrideQueue(token, requestId, reason) {
  return apiRequest(`/api/v1/scheduling/queue/${requestId}/override`, {
    method: "POST",
    token,
    body: { reason },
  });
}

export function getReservations(token, day) {
  const query = day ? `?day=${day}` : "";
  return apiRequest(`/api/v1/scheduling/reservations${query}`, { token });
}

export function getEligibleBookings(token) {
  return apiRequest("/api/v1/scheduling/eligible-bookings", { token });
}

export function getAvailabilityPreview(token, payload) {
  return apiRequest("/api/v1/scheduling/availability-preview", {
    method: "POST",
    token,
    body: payload,
  });
}

export function createReservation(token, payload) {
  return apiRequest("/api/v1/scheduling/reservations", {
    method: "POST",
    token,
    body: payload,
  });
}

export function getDayCalendar(token, day) {
  return apiRequest(`/api/v1/scheduling/calendar/day?day=${day}`, { token });
}

export function getWeekCalendar(token, weekOf) {
  return apiRequest(`/api/v1/scheduling/calendar/week?week_of=${weekOf}`, {
    token,
  });
}

export function recordRainfall(token, village, day, payload) {
  return apiRequest(
    `/api/v1/scheduling/rainfall/${encodeURIComponent(village)}/${day}`,
    { method: "PUT", token, body: payload },
  );
}

export function getRainfall(token, startDay, endDay, village) {
  const params = new URLSearchParams({
    start_day: startDay,
    end_day: endDay,
  });
  if (village) params.set("village", village);
  return apiRequest(`/api/v1/scheduling/rainfall?${params}`, { token });
}

export function rescheduleReservation(token, reservationId, payload) {
  return apiRequest(
    `/api/v1/scheduling/reservations/${reservationId}/reschedule`,
    { method: "POST", token, body: payload },
  );
}

export function listTravelTimes(token) {
  return apiRequest("/api/v1/village-travel-times", { token });
}
