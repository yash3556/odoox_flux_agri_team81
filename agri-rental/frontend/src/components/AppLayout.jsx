import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";

const links = [
  ["Overview", "/app", "grid"],
  ["Farmers", "/app/farmers", "users"],
  ["Bookings", "/app/bookings", "calendar"],
  ["Scheduling", "/app/scheduling", "clock"],
  ["Jobs", "/app/jobs", "briefcase"],
  ["Billing", "/app/billing", "receipt"],
  ["Notifications", "/app/notifications", "bell"],
  ["Incidents", "/app/incidents", "alert"],
];

export default function AppLayout() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? "sidebar--open" : ""}`}>
        <NavLink className="brand brand--sidebar" to="/" onClick={() => setOpen(false)}>
          <span className="brand-mark">D</span>
          <span>Dharti</span>
        </NavLink>
        <nav aria-label="Application navigation">
          {links.map(([label, path, icon]) => (
            <NavLink
              key={path}
              to={path}
              end={path === "/app"}
              onClick={() => setOpen(false)}
            >
              <span aria-hidden="true">{icon}</span>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar__role">
          <small>Signed in as</small>
          <strong>{user?.name}</strong>
          <span>{user?.role}</span>
        </div>
      </aside>

      <div className="app-content">
        <header className="topbar">
          <button
            className="icon-button"
            aria-label="Toggle navigation"
            onClick={() => setOpen((value) => !value)}
          >
            Menu
          </button>
          <span>Dharti Agri Rentals</span>
          <button className="button button--ghost" onClick={handleLogout}>
            Logout
          </button>
        </header>
        <main className="app-main">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
