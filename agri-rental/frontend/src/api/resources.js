import { apiRequest } from "./client";

export function listMachines(token) {
  return apiRequest("/api/v1/machines", { token });
}

export function listOperators(token) {
  return apiRequest("/api/v1/operators", { token });
}

export function getOperatorLeave(token, operatorId) {
  return apiRequest(`/api/v1/operators/${operatorId}/leave`, { token });
}
