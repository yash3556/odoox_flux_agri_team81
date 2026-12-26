import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import BookingsScreen from "./BookingsScreen";

const { createBooking, getBookings } = vi.hoisted(() => ({
  createBooking: vi.fn(),
  getBookings: vi.fn(),
}));

vi.mock("../api", () => ({
  createBooking: (...args) => createBooking(...args),
  getBookings: (...args) => getBookings(...args),
}));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({ token: "test-token" }),
}));

test("booking form sends an existing intake source and fields", async () => {
  getBookings.mockResolvedValue([]);
  createBooking.mockResolvedValue({ id: "request-1" });
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <BookingsScreen />
    </MemoryRouter>,
  );

  await waitFor(() => expect(getBookings).toHaveBeenCalled());
  await user.selectOptions(screen.getByLabelText(/source/i), "missed_call");
  await user.type(screen.getByLabelText(/contact name/i), "Ramesh");
  await user.type(screen.getByLabelText(/contact mobile/i), "9876543210");
  await user.click(screen.getByRole("button", { name: /save request/i }));

  expect(createBooking).toHaveBeenCalledWith(
    "test-token",
    expect.objectContaining({
      source: "missed_call",
      contact_name: "Ramesh",
      contact_mobile: "9876543210",
    }),
  );
  await waitFor(() =>
    expect(screen.getByLabelText(/contact name/i)).toHaveValue(""),
  );
});
