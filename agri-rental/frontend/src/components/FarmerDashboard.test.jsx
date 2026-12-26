import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import FarmerDashboard from "./FarmerDashboard";

const { createFarmerBooking, getFarmerDashboard } = vi.hoisted(() => ({
  createFarmerBooking: vi.fn(),
  getFarmerDashboard: vi.fn(),
}));

vi.mock("../api", () => ({
  getFarmerDashboard: (...args) => getFarmerDashboard(...args),
  createFarmerField: vi.fn(),
  createFarmerBooking: (...args) => createFarmerBooking(...args),
  fetchMyInvoiceHtml: vi.fn(),
  submitMyPaymentClaim: vi.fn(),
}));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({
    token: "farmer-token",
    user: { name: "Ramesh", role: "farmer" },
  }),
}));

test("renders real farmer dashboard data from the API", async () => {
  getFarmerDashboard.mockResolvedValueOnce({
    farmer: {
      id: "farmer-1",
      name: "Ramesh Patel",
      mobile: "9876543210",
      village: "Rau",
      district: "Indore",
    },
    fields: [
      {
        id: "field-1",
        name: "North Field",
        area_acres: 4,
        crop: "soybean",
        village: "Rau",
      },
    ],
    bookings: [
      {
        id: "booking-1",
        rental_type: "seed_drill",
        field_id: "field-1",
        requested_date: "2099-01-10",
        status: "received",
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    ],
    jobs: [],
    bills: [],
    notifications: [],
    machines: [
      {
        id: "machine-1",
        name: "Dharti Seed Drill",
        machine_type: "seed_drill",
      },
    ],
  });

  render(
    <MemoryRouter>
      <FarmerDashboard />
    </MemoryRouter>,
  );

  await waitFor(() =>
    expect(getFarmerDashboard).toHaveBeenCalledWith("farmer-token"),
  );
  expect((await screen.findAllByText(/Ramesh Patel/)).length).toBeGreaterThan(0);
  expect(screen.getAllByText("North Field").length).toBeGreaterThan(0);
  expect(screen.getAllByText(/seed drill/i).length).toBeGreaterThan(0);
  expect(screen.getByText("Total Bookings").nextElementSibling).toHaveTextContent("1");
});

test("maps tractor catalog type to the booking API rental type", async () => {
  getFarmerDashboard.mockResolvedValue({
    farmer: {
      id: "farmer-1",
      name: "Ramesh Patel",
      mobile: "9876543210",
      village: "Rau",
      district: "Indore",
    },
    fields: [],
    bookings: [],
    jobs: [],
    bills: [],
    notifications: [],
    machines: [
      {
        id: "machine-1",
        name: "Audit Tractor",
        machine_type: "tractor",
      },
    ],
  });
  createFarmerBooking.mockResolvedValueOnce({ id: "booking-1" });

  render(
    <MemoryRouter>
      <FarmerDashboard />
    </MemoryRouter>,
  );
  await screen.findAllByText("Audit Tractor");

  fireEvent.change(screen.getByLabelText(/machinery/i), {
    target: { value: "tractor_rotavator" },
  });
  fireEvent.change(screen.getByLabelText(/requested date/i), {
    target: { value: "2099-01-10" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: /submit machinery request/i }),
  );

  await waitFor(() =>
    expect(createFarmerBooking).toHaveBeenCalledWith(
      "farmer-token",
      expect.objectContaining({
        source: "farmer_portal",
        rental_type: "tractor_rotavator",
        requested_date: "2099-01-10",
      }),
    ),
  );
});

test("view all fields reveals every real field returned by the API", async () => {
  getFarmerDashboard.mockResolvedValue({
    farmer: {
      id: "farmer-1",
      name: "Ramesh Patel",
      mobile: "9876543210",
      village: "Rau",
      district: "Indore",
    },
    fields: Array.from({ length: 5 }, (_, index) => ({
      id: `field-${index + 1}`,
      name: `Field ${index + 1}`,
      area_acres: index + 1,
      crop: "soybean",
      village: "Rau",
    })),
    bookings: [],
    jobs: [],
    bills: [],
    notifications: [],
    machines: [],
  });

  render(
    <MemoryRouter>
      <FarmerDashboard />
    </MemoryRouter>,
  );
  await screen.findAllByText("Field 4");

  const fieldsPanel = screen.getByRole("heading", { name: "My Fields" }).closest(
    ".farmer-panel",
  );
  expect(within(fieldsPanel).queryByText("Field 5")).not.toBeInTheDocument();
  fireEvent.click(within(fieldsPanel).getByRole("button", { name: /view all/i }));
  expect(within(fieldsPanel).getByText("Field 5")).toBeInTheDocument();
});
