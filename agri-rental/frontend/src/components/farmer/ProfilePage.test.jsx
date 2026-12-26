import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, vi } from "vitest";

import { changeLanguage } from "../../i18n";
import ProfilePage from "./ProfilePage";

const { getFarmerProfile, updateFarmerProfile } = vi.hoisted(() => ({
  getFarmerProfile: vi.fn(),
  updateFarmerProfile: vi.fn(),
}));

vi.mock("../../api", () => ({
  getFarmerProfile: (...args) => getFarmerProfile(...args),
  updateFarmerProfile: (...args) => updateFarmerProfile(...args),
}));

vi.mock("../../auth/AuthContext", () => ({
  useAuth: () => ({ token: "farmer-token" }),
}));

afterEach(async () => {
  await act(async () => {
    await changeLanguage("en");
  });
});

test("fetches and edits the authenticated farmer profile", async () => {
  getFarmerProfile.mockResolvedValue({
    id: "farmer-1",
    name: "Ramesh Patel",
    mobile: "9876543210",
    email: null,
    village: "Rau",
    district: "Indore",
    state: "Madhya Pradesh",
    address: null,
    preferred_language: "english",
    created_at: "2026-01-01T00:00:00Z",
  });
  updateFarmerProfile.mockResolvedValue({
    id: "farmer-1",
    name: "Ramesh Kumar",
    mobile: "9876543210",
    email: "ramesh@example.com",
    village: "Rau",
    district: "Indore",
    state: "Madhya Pradesh",
    address: null,
    preferred_language: "hindi",
    created_at: "2026-01-01T00:00:00Z",
  });
  const user = userEvent.setup();

  render(
    <MemoryRouter>
      <ProfilePage />
    </MemoryRouter>,
  );

  await screen.findByRole("heading", { name: "Ramesh Patel" });
  await user.click(screen.getByRole("button", { name: /edit profile/i }));
  const name = screen.getByLabelText(/full name/i);
  await user.clear(name);
  await user.type(name, "Ramesh Kumar");
  await user.type(screen.getByLabelText(/^email/i), "ramesh@example.com");
  await user.click(screen.getByRole("button", { name: /save changes/i }));

  await waitFor(() =>
    expect(updateFarmerProfile).toHaveBeenCalledWith(
      "farmer-token",
      expect.objectContaining({
        name: "Ramesh Kumar",
        email: "ramesh@example.com",
      }),
    ),
  );
  // Mocked saved profile returns preferred_language: "hindi", so UI switches instantly.
  expect(await screen.findByText("प्रोफ़ाइल के बदलाव सहेजे गए।")).toBeInTheDocument();
  expect(document.documentElement.lang).toBe("hi");
});
