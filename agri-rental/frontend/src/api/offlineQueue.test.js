import { beforeEach, expect, test, vi } from "vitest";

import {
  clearOfflineQueue,
  enqueueOfflineRequest,
  flushOfflineQueue,
  getOfflineQueue,
  isQueueableRequest,
} from "./offlineQueue";
import { apiRequest } from "./client";

beforeEach(() => {
  clearOfflineQueue();
  vi.restoreAllMocks();
});

test("queues only safe write requests and skips auth/uploads", () => {
  expect(isQueueableRequest("/api/v1/finance/expenses", "POST", { a: 1 })).toBe(true);
  expect(isQueueableRequest("/api/v1/farmers", "GET", null)).toBe(false);
  expect(isQueueableRequest("/api/v1/auth/login", "POST", {})).toBe(false);
  expect(isQueueableRequest("/api/v1/jobs/1/completion-photo", "POST", new FormData())).toBe(false);
  expect(isQueueableRequest("/api/v1/billing/webhooks/razorpay", "POST", {})).toBe(false);
});

test("saves write requests locally when offline and auto-syncs when back online", async () => {
  Object.defineProperty(navigator, "onLine", { value: false, configurable: true });
  const res = await apiRequest("/api/v1/finance/expenses", {
    method: "POST",
    token: "tok",
    body: { category: "fuel", amount_paise: 50000 },
  });
  expect(res._offlineQueued).toBe(true);
  expect(getOfflineQueue()).toHaveLength(1);

  Object.defineProperty(navigator, "onLine", { value: true, configurable: true });
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 201 });
  vi.stubGlobal("fetch", fetchMock);

  const syncedSpy = vi.fn();
  const result = await flushOfflineQueue({ token: "tok", onSynced: syncedSpy });
  expect(result.synced).toBe(1);
  expect(result.remaining).toBe(0);
  expect(getOfflineQueue()).toHaveLength(0);
  expect(syncedSpy).toHaveBeenCalledWith(1);
  expect(fetchMock).toHaveBeenCalledWith(
    "/api/v1/finance/expenses",
    expect.objectContaining({ method: "POST" }),
  );
});

test("retains queued items when network fails mid-sync", async () => {
  Object.defineProperty(navigator, "onLine", { value: true, configurable: true });
  enqueueOfflineRequest({ path: "/api/v1/villages", method: "POST", body: { name: "Test" } });
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

  const result = await flushOfflineQueue({ token: "tok" });
  expect(result.synced).toBe(0);
  expect(result.remaining).toBe(1);
  expect(getOfflineQueue()[0].attempts).toBe(1);
});
