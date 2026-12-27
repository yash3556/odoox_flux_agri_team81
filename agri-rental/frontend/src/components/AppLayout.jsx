import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  AlertTriangle, BarChart3, Bell, BookOpen, Briefcase, CalendarDays,
  CreditCard, Droplets, Gauge, Grid2X2, HandCoins, HelpCircle, Landmark,
  Leaf, LogOut, MapPin, Menu, Package, Receipt, Settings, Tractor,
  TrendingUp, UserRound, Users, Wallet, Wrench, X,
} from "lucide-react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { tEnum } from "../i18n/helpers";
import Logo from "./Logo";
import OfflineSyncBadge from "./OfflineSyncBadge";
import { LanguagePicker, ThemeToggle } from "./ThemeControls";

const adminLinks = [
  ["nav.overview", "/app", Grid2X2],
  ["nav.farmers", "/app/farmers", Users],
  ["nav.villages", "/app/villages", MapPin],
  ["nav.bookings", "/app/bookings", CalendarDays],
  ["nav.scheduling", "/app/scheduling", Gauge],
  ["nav.machinery", "/app/machinery", Tractor],
  ["nav.operators", "/app/operators", UserRound],
  ["nav.jobs", "/app/jobs", Briefcase],
  ["nav.tools", "/app/tools", Package],
  ["nav.fuel", "/app/fuel", Droplets],
  ["nav.maintenance", "/app/maintenance", Wrench],
  ["nav.incidents", "/app/incidents", AlertTriangle],
  ["nav.billing", "/app/billing", Receipt],
  ["nav.payments", "/app/payments", CreditCard],
  ["nav.expenses", "/app/expenses", Wallet],
  ["nav.subsidies", "/app/subsidies", HandCoins],
  ["nav.payroll", "/app/payroll", Users],
  ["nav.loans", "/app/loans", Landmark],
  ["nav.notifications", "/app/notifications", Bell],
  ["nav.reports", "/app/reports", BarChart3],
  ["nav.settings", "/app/settings", Settings],
];

const ownerLinks = [
  ["nav.businessOverview", "/owner", TrendingUp],
  ["nav.pnl", "/owner/pnl", BarChart3],
  ["nav.machineryProfit", "/owner/machinery", Tractor],
  ["nav.receivables", "/owner/receivables", CreditCard],
  ["nav.expenses", "/owner/expenses", Wallet],
  ["nav.payroll", "/owner/payroll", Users],
  ["nav.loans", "/owner/loans", Landmark],
  ["nav.subsidies", "/owner/subsidies", HandCoins],
];

const operatorLinks = [
  ["nav.myDashboard", "/operator", Grid2X2],
  ["nav.myJobs", "/operator/jobs", Briefcase],
  ["nav.fuelRecords", "/operator/fuel", Droplets],
  ["nav.breakdowns", "/operator/incidents", AlertTriangle],
  ["nav.alerts", "/operator/alerts", Wrench],
  ["nav.attendanceWages", "/operator/wages", Wallet],
];

const farmerLinks = [
  ["nav.myDashboard", "/app/farmer", "dashboard", Grid2X2],
  ["nav.myProfile", "/app/farmer/profile", "profile", UserRound],
  ["nav.myFields", "/app/farmer/fields", "fields", Leaf],
  ["nav.machinery", "/app/farmer#machinery", "machinery", Tractor],
  ["nav.bookMachine", "/app/farmer#book-machinery", "book-machinery", CalendarDays],
  ["nav.myBookings", "/app/farmer#bookings", "bookings", BookOpen],
  ["nav.notifications", "/app/farmer#notifications", "notifications", Bell],
  ["nav.billing", "/app/farmer#billing", "billing", CreditCard],
  ["nav.help", "/app/farmer#help", "help", HelpCircle],
];

const farmerBottom = [
  ["nav.myDashboard", "/app/farmer", "dashboard", Grid2X2],
  ["nav.bookMachine", "/app/farmer#book-machinery", "book-machinery", CalendarDays],
  ["nav.myBookings", "/app/farmer#bookings", "bookings", BookOpen],
  ["nav.billing", "/app/farmer#billing", "billing", CreditCard],
  ["nav.myFields", "/app/farmer/fields", "fields", Leaf],
];

export default function AppLayout() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const role = user?.role;
  const isFarmer = role === "farmer";
  const navItems = role === "owner" ? ownerLinks : role === "operator" ? operatorLinks : adminLinks;

  useEffect(() => {
    document.title = t("layout.titleApp");
  }, [i18n.language, t]);

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="app-shell">
      {open && (
        <div
          className="dh-sidebar-backdrop"
          aria-hidden="true"
          onClick={() => setOpen(false)}
        />
      )}
      <aside className={`sidebar ${open ? "sidebar--open" : ""}`}>
        <NavLink className="brand brand--sidebar" to="/" onClick={() => setOpen(false)}>
          <Logo size={34} showText lightText subtitle="Agri Rentals" />
        </NavLink>
        <button className="sidebar__close" type="button" aria-label={t("common.close")} onClick={() => setOpen(false)}>
          <X size={20} />
        </button>
        <nav aria-label={t("layout.appNav")}>
          {isFarmer
            ? farmerLinks.map(([key, path, hash, Icon]) => {
                const dedicated = path.startsWith("/app/farmer/profile") || path.startsWith("/app/farmer/fields");
                const active = dedicated
                  ? location.pathname === path || (path === "/app/farmer/fields" && location.pathname.startsWith("/app/farmer/fields/"))
                  : location.pathname === "/app/farmer" && (location.hash === `#${hash}` || (!location.hash && hash === "dashboard"));
                return (
                  <Link className={active ? "active" : ""} key={hash} to={path} onClick={() => setOpen(false)}>
                    <Icon size={17} aria-hidden="true" />
                    <span>{t(key)}</span>
                  </Link>
                );
              })
            : navItems.map(([key, path, Icon]) => (
                <NavLink key={path} to={path} end={path === "/app" || path === "/owner" || path === "/operator"} onClick={() => setOpen(false)}>
                  <Icon size={17} aria-hidden="true" />
                  <span>{t(key)}</span>
                </NavLink>
              ))}
        </nav>
        <div className="sidebar__role">
          <small>{t("common.signedInAs")}</small>
          <strong>{user?.name}</strong>
          <span>{tEnum(t, user?.role)}</span>
        </div>
        <button className="sidebar__logout" type="button" onClick={handleLogout}>
          <LogOut size={18} /> {t("common.logout")}
        </button>
      </aside>

      <div className="app-content">
        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <button className="icon-button" aria-label={t("layout.toggleNav")} onClick={() => setOpen((v) => !v)}>
              <Menu size={18} /> <span>{t("common.menu")}</span>
            </button>
            <span style={{ fontWeight: 600 }}>{t("appName")}</span>
          </div>
          <div className="dh-topbar-controls">
            <OfflineSyncBadge />
            <LanguagePicker />
            <ThemeToggle compact />
            <button className="button button--ghost" onClick={handleLogout}>
              <LogOut size={16} /> <span>{t("common.logout")}</span>
            </button>
          </div>
        </header>
        <main className="app-main">
          <Outlet />
        </main>
        {isFarmer && (
          <nav className="dh-bottom-nav" aria-label={t("layout.farmerNav")}>
            {farmerBottom.map(([key, path, hash, Icon]) => {
              const active = path.startsWith("/app/farmer/fields")
                ? location.pathname.startsWith("/app/farmer/fields")
                : location.pathname === "/app/farmer" && (location.hash === `#${hash}` || (!location.hash && hash === "dashboard"));
              return (
                <Link key={hash} to={path} className={active ? "active" : ""}>
                  <Icon size={19} aria-hidden="true" />
                  <span>{t(key)}</span>
                </Link>
              );
            })}
          </nav>
        )}
      </div>
    </div>
  );
}
