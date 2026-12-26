import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import LoginPage from "./LoginPage";

const { login } = vi.hoisted(() => ({ login: vi.fn() }));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({
    login,
    isAuthenticated: false,
    loading: false,
  }),
}));

test("admin/staff login submits the actual phone and password fields", async () => {
  login.mockResolvedValueOnce({ access_token: "token" });
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>,
  );

  await user.type(screen.getByLabelText(/phone number/i), "9876543210");
  await user.type(screen.getByLabelText(/password/i), "test-password");
  await user.click(screen.getByRole("button", { name: /sign in/i }));

  expect(login).toHaveBeenCalledWith("9876543210", "test-password");
});
