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
