import { useTranslation } from "react-i18next";
import { CalendarDays, CheckCircle2, Clock3, Plus, Tractor, UserRound } from "lucide-react";

import { tLocaleDate } from "../../i18n/helpers";
import { StatCard } from "./FarmerDashboardUi";

export default function FarmerDashboardOverview({
  profile,
  stats,
  user,
  filter,
  setFilter,
  navigate,
  scrollTo,
}) {
  const { t, i18n } = useTranslation();
  const currentDate = new Intl.DateTimeFormat(tLocaleDate(i18n.language), {
    weekday: "long", day: "numeric", month: "long", year: "numeric",
  }).format(new Date());
  const hour = new Date().getHours();
  const greeting =
    hour < 12 ? t("overview.morning") : hour < 17 ? t("overview.afternoon") : t("overview.evening");

  function selectStat(value) {
    setFilter(value);
    scrollTo("bookings");
  }

  return (
    <>
      <section className="farmer-welcome" id="profile">
        <div>
          <span className="farmer-welcome__eyebrow">{currentDate}</span>
          <h1>{greeting}, {profile?.name || user?.name || t("status.farmer")}</h1>
          <p>{t("farmer.subtitle")}</p>
          <div className="farmer-welcome__actions">
            <button type="button" onClick={() => scrollTo("book-machinery")}>
              <Tractor size={18} /> {t("farmer.bookMachinery")}
            </button>
            <button type="button" className="secondary" onClick={() => navigate("/app/farmer/fields?action=add")}>
              <Plus size={18} /> {t("farmer.addNewField")}
            </button>
          </div>
        </div>
        <div className="farmer-welcome__profile">
          <span><UserRound size={24} /></span>
          <div>
            <small>{t("farmer.registeredFarmer")}</small>
            <strong>{profile?.name || user?.name}</strong>
            <p>{profile?.mobile || user?.phone}</p>
            <p>{profile?.village}{profile?.district ? `, ${profile.district}` : ""}</p>
          </div>
        </div>
      </section>

      <section className="farmer-dashboard__stats" aria-label={t("farmer.totalBookings")}>
        <StatCard icon={CalendarDays} label={t("farmer.totalBookings")} value={stats.total} tone="green" active={filter === "all"} onClick={() => selectStat("all")} />
        <StatCard icon={Clock3} label={t("farmer.activeBookings")} value={stats.active} tone="blue" active={filter === "active"} onClick={() => selectStat("active")} />
        <StatCard icon={CheckCircle2} label={t("farmer.completedBookings")} value={stats.completed} tone="purple" active={filter === "completed"} onClick={() => selectStat("completed")} />
        <StatCard icon={Clock3} label={t("farmer.pendingBookings")} value={stats.pending} tone="amber" active={filter === "pending"} onClick={() => selectStat("pending")} />
      </section>
    </>
  );
}
