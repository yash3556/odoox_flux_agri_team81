import { apiRequest } from "./client";

export function login(phone, password) {
  return apiRequest("/api/v1/auth/login", {
    method: "POST",
    body: { phone, password },
  });
}

export function getCurrentUser(token) {
  return apiRequest("/api/v1/auth/me", { token });
}

export function requestOtp(mobile) {
  return apiRequest("/api/v1/auth/otp/request", {
    method: "POST",
    body: { mobile },
  });
}

export function verifyOtp(mobile, code) {
  return apiRequest("/api/v1/auth/otp/verify", {
    method: "POST",
    body: { mobile, code },
  });
}
