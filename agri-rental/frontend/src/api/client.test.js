import { afterEach, expect, test, vi } from "vitest";

import { changeLanguage } from "../i18n";
import { apiRequest } from "./client";

afterEach(async () => {
  await changeLanguage("en");
});

test("formats FastAPI 422 errors using translated field and reason instead of raw msg", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      status: 422,
      headers: { get: () => "application/json" },
      json: async () => ({
        detail: [{ loc: ["body", "rental_type"], type: "enum", msg: "Input should be a valid enum" }],
      }),
      text: async () => "",
    }),
  );

  await expect(apiRequest("/api/v1/test")).rejects.toThrow("Rental type: select a valid option");
  await changeLanguage("hi");
  await expect(apiRequest("/api/v1/test")).rejects.toThrow("किराया सेवा प्रकार: मान्य विकल्प चुनें");
});

test("translates detail.code and never exposes raw detail.message for known or unknown codes", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn()
      .mockResolvedValueOnce({
        ok: false,
        status: 409,
        headers: { get: () => "application/json" },
        json: async () => ({ detail: { code: "RESOURCE_TIME_CONFLICT", message: "RAW BACKEND TEXT" } }),
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 500,
        headers: { get: () => "application/json" },
        json: async () => ({ detail: { code: "SOME_NEW_CODE", message: "SECRET RAW SERVER ERROR" } }),
      }),
  );

  await changeLanguage("hi");
  await expect(apiRequest("/api/v1/conflict")).rejects.toThrow("यह मशीन या ऑपरेटर उस समय पहले से बुक है।");
  await expect(apiRequest("/api/v1/unknown")).rejects.toThrow("कुछ गलत हो गया। कृपया पुनः प्रयास करें।");
});

test("returns null cleanly on 204 No Content without JSON parse error", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: true,
      status: 204,
      headers: { get: () => "application/json" },
      json: async () => {
        throw new SyntaxError("Unexpected end of JSON input");
      },
      text: async () => "",
    }),
  );

  await expect(apiRequest("/api/v1/operators/1/leave/2", { method: "DELETE" })).resolves.toBeNull();
});
