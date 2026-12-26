import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

import ProtectedRoute from "./ProtectedRoute";

vi.mock("./AuthContext", () => ({
  useAuth: () => ({ isAuthenticated: false, loading: false }),
}));

test("protected routes redirect unauthenticated users to login", () => {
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
