import { act, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";

import en from "./locales/en.json";
import hi from "./locales/hi.json";
import i18n, { changeLanguage } from "./index";
import { MonthlyBarChart, SubsidyPipelineChart } from "../components/AnalyticsCharts";
import OfflineSyncBadge from "../components/OfflineSyncBadge";
import { LanguagePicker } from "../components/ThemeControls";
import { StatusBadge } from "../components/ui";
import { ThemeProvider } from "../theme/ThemeContext";
import { ToastProvider } from "../components/Toast";

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({ token: "test-token", user: { name: "Admin", role: "admin" } }),
}));

function flattenKeys(obj, prefix = "") {
  return Object.entries(obj).flatMap(([key, val]) => {
    const full = prefix ? `${prefix}.${key}` : key;
    return val && typeof val === "object" && !Array.isArray(val) ? flattenKeys(val, full) : [full];
  });
}

afterEach(async () => {
  await act(async () => {
    await changeLanguage("en");
  });
});

test("en.json and hi.json have identical key sets", () => {
  const enKeys = new Set(flattenKeys(en));
  const hiKeys = new Set(flattenKeys(hi));
  const missingInHi = [...enKeys].filter((k) => !hiKeys.has(k));
  const extraInHi = [...hiKeys].filter((k) => !enKeys.has(k));
  expect(missingInHi).toEqual([]);
  expect(extraInHi).toEqual([]);
});

test("language picker enables only English and Hindi and disables coming-soon languages", () => {
  render(
    <ThemeProvider>
      <LanguagePicker />
    </ThemeProvider>,
  );
  const options = screen.getAllByRole("option");
  const enabled = options.filter((opt) => !opt.disabled).map((opt) => opt.value);
  const disabled = options.filter((opt) => opt.disabled);
  expect(enabled).toEqual(["en", "hi"]);
  expect(disabled.length).toBeGreaterThan(0);
  expect(disabled[0].textContent).toMatch(/coming soon/i);
});

test("switching to Hindi translates charts, status badges, and offline badge", async () => {
  render(
    <MemoryRouter>
      <ThemeProvider>
        <ToastProvider>
          <OfflineSyncBadge />
          <StatusBadge>available</StatusBadge>
          <StatusBadge>bank_transfer</StatusBadge>
          <MonthlyBarChart
            title={i18n.t("charts.monthlyTitle")}
            data={[{ month: "2026-12", revenue_paise: 171000, collected_paise: 100000, expense_paise: 50000 }]}
          />
          <SubsidyPipelineChart applied={400000} approved={400000} received={200000} pending={200000} />
        </ToastProvider>
      </ThemeProvider>
    </MemoryRouter>,
  );

  expect(screen.getByText("Online")).toBeInTheDocument();
  expect(screen.getByText("available")).toBeInTheDocument();
  expect(screen.getByText("Bank Transfer")).toBeInTheDocument();

  await act(async () => {
    await changeLanguage("hi");
  });

  await waitFor(() => {
    expect(document.documentElement.lang).toBe("hi");
    expect(window.localStorage.getItem("dharti_lang")).toBe("hi");
    expect(screen.getByText("ऑनलाइन")).toBeInTheDocument();
    expect(screen.getByText("उपलब्ध")).toBeInTheDocument();
    expect(screen.getByText("बैंक ट्रांसफर")).toBeInTheDocument();
    expect(screen.getByText("सब्सिडी स्थिति")).toBeInTheDocument();
  });

  await act(async () => {
    await changeLanguage("ur");
  });
  expect(document.documentElement.dir).toBe("rtl");
  await act(async () => {
    await changeLanguage("en");
  });
  expect(document.documentElement.dir).toBe("ltr");
});
