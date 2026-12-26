import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import FieldsPage from "./FieldsPage";

const {
  createFarmerField,
  deleteFarmerField,
  getFarmerFields,
  getFarmerProfile,
  updateFarmerField,
} = vi.hoisted(() => ({
  createFarmerField: vi.fn(),
  deleteFarmerField: vi.fn(),
  getFarmerFields: vi.fn(),
  getFarmerProfile: vi.fn(),
  updateFarmerField: vi.fn(),
}));

vi.mock("../../api", () => ({
  createFarmerField: (...args) => createFarmerField(...args),
  deleteFarmerField: (...args) => deleteFarmerField(...args),
  getFarmerFields: (...args) => getFarmerFields(...args),
  getFarmerProfile: (...args) => getFarmerProfile(...args),
  updateFarmerField: (...args) => updateFarmerField(...args),
}));

vi.mock("../../auth/AuthContext", () => ({
  useAuth: () => ({ token: "farmer-token" }),
}));

const profile = {
  name: "Ramesh Patel",
  mobile: "9876543210",
  village: "Rau",
  district: "Indore",
  state: "Madhya Pradesh",
};

const field = {
  id: "field-1",
  name: "North Field",
  area_value: 2,
  area_unit: "acre",
  area_acres: 2,
  crop: "soybean",
  soil_type: "Black soil",
  village: "Rau",
  district: "Indore",
};

beforeEach(() => {
  getFarmerFields.mockResolvedValue([field]);
  getFarmerProfile.mockResolvedValue(profile);
  createFarmerField.mockResolvedValue({ id: "field-2" });
  updateFarmerField.mockResolvedValue({ ...field, name: "Renamed Field" });
  deleteFarmerField.mockResolvedValue("");
});

test("creates a field using the real field API", async () => {
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <FieldsPage />
    </MemoryRouter>,
  );

  await screen.findByText("North Field");
  await user.click(screen.getByRole("button", { name: /add new field/i }));
  await user.type(screen.getByLabelText(/field name/i), "South Field");
  await user.type(screen.getByLabelText(/total land area/i), "3");
  await user.type(screen.getByLabelText(/crop type/i), "wheat");
  await user.click(screen.getByRole("button", { name: /^add field$/i }));

  await waitFor(() =>
    expect(createFarmerField).toHaveBeenCalledWith(
      "farmer-token",
      expect.objectContaining({
        name: "South Field",
        area_value: 3,
        area_unit: "acre",
        crop: "wheat",
        village: "Rau",
        district: "Indore",
      }),
    ),
  );
});

test("updates and deletes a field through real field APIs", async () => {
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <FieldsPage />
    </MemoryRouter>,
  );

  await screen.findByText("North Field");
  await user.click(screen.getByRole("button", { name: /^edit$/i }));
  const name = screen.getByLabelText(/field name/i);
  await user.clear(name);
  await user.type(name, "Renamed Field");
  await user.click(screen.getByRole("button", { name: /save changes/i }));

  await waitFor(() =>
    expect(updateFarmerField).toHaveBeenCalledWith(
      "farmer-token",
      "field-1",
      expect.objectContaining({ name: "Renamed Field" }),
    ),
  );

  await user.click(screen.getByRole("button", { name: /^delete$/i }));
  await user.click(screen.getByRole("button", { name: /delete field/i }));
  await waitFor(() =>
    expect(deleteFarmerField).toHaveBeenCalledWith("farmer-token", "field-1"),
  );
});
