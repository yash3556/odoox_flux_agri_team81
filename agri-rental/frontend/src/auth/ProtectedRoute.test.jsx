import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

import ProtectedRoute from "./ProtectedRoute";

const { authState } = vi.hoisted(() => ({
  authState: {
    isAuthenticated: false,
    loading: false,
    user: null,
  },
}));

vi.mock("./AuthContext", () => ({
  useAuth: () => authState,
}));

test("protected routes redirect unauthenticated users to login", () => {
  authState.isAuthenticated = false;
  authState.loading = false;
  authState.user = null;
  render(
    <MemoryRouter initialEntries={["/app"]}>
      <Routes>
        <Route element={<ProtectedRoute />}>
          <Route path="/app" element={<div>Protected</div>} />
        </Route>
        <Route path="/login" element={<div>Login route</div>} />
      </Routes>
    </MemoryRouter>,
  );

  expect(screen.getByText("Login route")).toBeInTheDocument();
});

test("farmer routes redirect staff users to the staff dashboard", () => {
  authState.isAuthenticated = true;
  authState.loading = false;
  authState.user = { role: "staff" };

  render(
    <MemoryRouter initialEntries={["/app/farmer"]}>
      <Routes>
        <Route element={<ProtectedRoute allowedRoles={["farmer"]} />}>
          <Route path="/app/farmer" element={<div>Farmer dashboard</div>} />
        </Route>
        <Route path="/app" element={<div>Staff dashboard</div>} />
      </Routes>
    </MemoryRouter>,
  );

  expect(screen.getByText("Staff dashboard")).toBeInTheDocument();
});
