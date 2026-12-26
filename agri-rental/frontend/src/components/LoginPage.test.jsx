import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import LoginPage from "./LoginPage";

const { login, loginWithOtp, requestOtp } = vi.hoisted(() => ({
  login: vi.fn(),
  loginWithOtp: vi.fn(),
  requestOtp: vi.fn(),
}));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({
    login,
    loginWithOtp,
    isAuthenticated: false,
    loading: false,
  }),
}));

vi.mock("../api", () => ({
  requestOtp: (...args) => requestOtp(...args),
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

test("farmer login requests and verifies an OTP", async () => {
  requestOtp.mockResolvedValueOnce({ message: "OTP sent" });
  loginWithOtp.mockResolvedValueOnce({ access_token: "farmer-token" });
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>,
  );

  await user.click(screen.getByRole("button", { name: "Farmer login" }));
  await user.type(
    screen.getByLabelText(/registered mobile number/i),
    "9876543210",
  );
  await user.click(screen.getByRole("button", { name: /send otp/i }));
  await user.type(screen.getByLabelText(/6-digit otp/i), "123456");
  await user.click(
    screen.getByRole("button", { name: /verify and continue/i }),
  );

  expect(requestOtp).toHaveBeenCalledWith("9876543210");
  expect(loginWithOtp).toHaveBeenCalledWith("9876543210", "123456");
});
