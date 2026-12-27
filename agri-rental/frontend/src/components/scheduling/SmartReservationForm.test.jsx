import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";

import SmartReservationForm from "./SmartReservationForm";

const { getEligibleBookings, getAvailabilityPreview, createReservation } = vi.hoisted(() => ({
  getEligibleBookings: vi.fn(),
  getAvailabilityPreview: vi.fn(),
  createReservation: vi.fn(),
}));

vi.mock("../../api", () => ({
  getEligibleBookings: (...a) => getEligibleBookings(...a),
  getAvailabilityPreview: (...a) => getAvailabilityPreview(...a),
  createReservation: (...a) => createReservation(...a),
}));

test("selects booking, disables unavailable operator & incompatible machine, and creates reservation", async () => {
  getEligibleBookings.mockResolvedValue([
    {
      id: "bk-1",
      farmer_name: "Harish Patel",
      village: "Sanwer",
      rental_type: "tractor_rotavator",
      requested_date: "2026-12-28",
      status: "received",
      queue_position: 1,
      required_machine_types: ["tractor"],
      schedulable: true,
    },
  ]);
  getAvailabilityPreview.mockImplementation(async (_tok, payload) => ({
    booking: { id: "bk-1", farmer_name: "Harish Patel", village: "Sanwer", rental_type: "tractor_rotavator", requested_date: "2026-12-28" },
    duration_minutes: 120,
    travel_estimate_minutes: 0,
    operators: [
      { id: "op-1", employee_code: "OP-01", name: "Ramesh", shift_summary: "06:00–20:00", existing_assignments: 0, travel_minutes: 0, available: true, reason_code: null, reason: null },
      { id: "op-2", employee_code: "OP-02", name: "Suresh", shift_summary: "06:00–20:00", existing_assignments: 0, travel_minutes: 0, available: false, reason_code: "OPERATOR_ON_LEAVE", reason: "On leave" },
    ],
    machines: [
      { id: "m-1", code: "TR-01", name: "Mahindra 575", registration_number: "MP09AB1011", machine_type: "tractor", availability_status: "available", compatible: true, available: true, reason_code: null, reason: null },
      { id: "m-2", code: "SD-01", name: "Seed Drill #1", registration_number: "MP09SD2011", machine_type: "seed_drill", availability_status: "available", compatible: false, available: false, reason_code: "MACHINE_COMBINATION_INVALID", reason: "Incompatible" },
    ],
    conflicts: [],
    can_create: Boolean(payload.operator_id && payload.machine_ids?.includes("m-1")),
  }));
  createReservation.mockResolvedValue({ id: "res-1" });

  const onCreated = vi.fn();
  const user = userEvent.setup();
  render(<SmartReservationForm token="tok" onCreated={onCreated} />);

  await user.click(await screen.findByRole("button", { name: /Harish Patel/i }));
  const leaveOpBtn = await screen.findByRole("button", { name: /OP-02/i });
  expect(leaveOpBtn).toBeDisabled();
  const seedDrillBtn = screen.getByRole("button", { name: /SD-01/i });
  expect(seedDrillBtn).toBeDisabled();

  await user.click(screen.getByRole("button", { name: /OP-01/i }));
  await user.click(screen.getByRole("button", { name: /TR-01/i }));

  const reviewBtn = await screen.findByRole("button", { name: /Review & confirm/i });
  await waitFor(() => expect(reviewBtn).toBeEnabled());
  await user.click(reviewBtn);
  await user.click(screen.getByRole("button", { name: /Confirm & create reservation/i }));

  await waitFor(() =>
    expect(createReservation).toHaveBeenCalledWith(
      "tok",
      expect.objectContaining({
        booking_request_id: "bk-1",
        operator_id: "op-1",
        machine_ids: ["m-1"],
      }),
    ),
  );
  expect(onCreated).toHaveBeenCalled();
});
