import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

import { AuthProvider, useAuth } from "./AuthContext";

function AuthProbe() {
  const { login, user, token, isAuthenticated } = useAuth();
  return (
    <>
      <button onClick={() => login("9000000001", "test-password")}>
        Login
      </button>
      <span data-testid="role">{user?.role || ""}</span>
      <span data-testid="token">{token}</span>
      <span data-testid="authenticated">{String(isAuthenticated)}</span>
    </>
  );
}

function jsonResponse(body) {
  return {
    ok: true,
    status: 200,
    headers: { get: () => "application/json" },
    json: async () => body,
    text: async () => JSON.stringify(body),
  };
}

test("login stores token, maps user role and attaches Bearer token", async () => {
  sessionStorage.clear();
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      jsonResponse({
        access_token: "access-token",
        token_type: "bearer",
        user: { id: "admin-id", name: "Admin", role: "admin" },
      }),
    )
    .mockResolvedValueOnce(
      jsonResponse({
        id: "admin-id",
        name: "Admin",
        phone: "9000000001",
        role: "admin",
      }),
    );
  vi.stubGlobal("fetch", fetchMock);
  const user = userEvent.setup();

  render(
    <AuthProvider>
      <AuthProbe />
    </AuthProvider>,
  );
  await user.click(screen.getByRole("button", { name: "Login" }));

  await waitFor(() => {
    expect(screen.getByTestId("authenticated")).toHaveTextContent("true");
  });
  expect(fetchMock.mock.calls[0][1].body).toBe(
    JSON.stringify({ phone: "9000000001", password: "test-password" }),
  );
  expect(sessionStorage.getItem("dharti_auth_token")).toBe("access-token");
  expect(screen.getByTestId("role")).toHaveTextContent("admin");
  expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe(
    "Bearer access-token",
  );
});
