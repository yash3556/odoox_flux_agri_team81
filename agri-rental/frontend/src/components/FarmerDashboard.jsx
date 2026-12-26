import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router-dom";

import { createFarmerBooking, getFarmerDashboard } from "../api";
import { useAuth } from "../auth/AuthContext";
import FarmerDashboardActions from "./farmer-dashboard/FarmerDashboardActions";
import FarmerDashboardLand from "./farmer-dashboard/FarmerDashboardLand";
import FarmerDashboardOverview from "./farmer-dashboard/FarmerDashboardOverview";
import FarmerDashboardSchedule from "./farmer-dashboard/FarmerDashboardSchedule";
import { DashboardSkeleton } from "./farmer-dashboard/FarmerDashboardUi";
import { buildDashboardView } from "./farmer-dashboard/FarmerDashboardUtils";

export default function FarmerDashboard() {
  const { token, user } = useAuth();
  const { t } = useTranslation();
  const location = useLocation();
  const navigate = useNavigate();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [noticeKey, setNoticeKey] = useState("");
  const [filter, setFilter] = useState("all");
  const [showAllBookings, setShowAllBookings] = useState(false);
  const [showAllFields, setShowAllFields] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setDashboard(await getFarmerDashboard(token));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (loading) return;
    const targetId = location.hash.replace("#", "");
    if (targetId) {
      requestAnimationFrame(() =>
        document.getElementById(targetId)?.scrollIntoView({ behavior: "smooth", block: "start" }),
      );
    } else {
      window.scrollTo({ top: 0, behavior: "auto" });
    }
  }, [location.hash, loading]);

  const view = useMemo(() => buildDashboardView(dashboard, filter), [dashboard, filter]);

  async function submitBooking(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setBusy(true);
    setError("");
    setNoticeKey("");
    const form = new FormData(formElement);
    const area = form.get("reported_area_value");
    try {
      await createFarmerBooking(token, {
        source: "farmer_portal",
        field_id: form.get("field_id") || null,
        village: view.profile?.village || null,
        district: view.profile?.district || null,
        rental_type: form.get("rental_type"),
        requested_date: form.get("requested_date"),
        reported_area_value: area ? Number(area) : null,
        reported_area_unit: area ? form.get("reported_area_unit") : null,
        crop: form.get("crop") || null,
        notes: form.get("notes") || null,
      });
      setNoticeKey("farmerPages.requestSubmitted");
      formElement.reset();
      await load();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  function scrollTo(id) {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  if (loading) return <DashboardSkeleton />;

  return (
    <div className="farmer-dashboard">
      {error && (
        <div className="farmer-error-banner" role="alert">
          <span>{error}</span>
          <button type="button" onClick={load}>{t("farmerPages.retry")}</button>
        </div>
      )}
      {noticeKey && <div className="farmer-success-banner">{t(noticeKey)}</div>}
      <FarmerDashboardOverview
        profile={view.profile}
        stats={view.stats}
        user={user}
        filter={filter}
        setFilter={setFilter}
        navigate={navigate}
        scrollTo={scrollTo}
      />
      <FarmerDashboardSchedule
        view={view}
        showAll={showAllBookings}
        setShowAll={setShowAllBookings}
        selected={selectedBooking}
        setSelected={setSelectedBooking}
        setFilter={setFilter}
      />
      <FarmerDashboardLand
        view={view}
        showAll={showAllFields}
        setShowAll={setShowAllFields}
        navigate={navigate}
      />
      <FarmerDashboardActions
        view={view}
        busy={busy}
        scrollTo={scrollTo}
        onSubmit={submitBooking}
      />
    </div>
  );
}
