import { useTranslation } from "react-i18next";
import { CalendarDays, ChevronRight, Leaf, MapPin, Tractor, X } from "lucide-react";

import { tEnum } from "../../i18n/helpers";
import { formatDate, formatTime } from "./FarmerDashboardUtils";
import { EmptyState, SectionHeading } from "./FarmerDashboardUi";

export default function FarmerDashboardSchedule({
  view, showAll, setShowAll, selected, setSelected, setFilter,
}) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  function showAllBookings() {
    setFilter("all");
    setShowAll((current) => !current);
  }

  function itemLabel(item) {
    return item.rentalType ? tEnum(t, item.rentalType) : t("farmerPages.machineryNotSet");
  }

  function dateLabel(val) {
    return formatDate(val, {}, lang) || t("farmerPages.dateNotSet");
  }

  return (
    <section className="farmer-dashboard__grid">
      <div className="farmer-panel farmer-bookings" id="bookings">
        <SectionHeading
          eyebrow={t("farmer.yourSchedule")}
          title={t("farmer.upcomingBookings")}
          action={
            <button className="farmer-link-button" type="button" onClick={showAllBookings}>
              {showAll ? t("common.showLess") : t("common.viewAll")}
              <ChevronRight size={15} />
            </button>
          }
        />
        {view.filteredUpcoming.length === 0 ? (
          <EmptyState icon={CalendarDays} title={t("farmer.noUpcoming")} description={t("farmer.noUpcomingSub")} />
        ) : (
          <div className="farmer-booking-list">
            {view.filteredUpcoming
              .slice(0, showAll ? view.filteredUpcoming.length : 5)
              .map((item) => (
                <article className="farmer-booking-card" key={item.booking.id}>
                  <span className="farmer-booking-card__icon"><Tractor size={22} /></span>
                  <div>
                    <strong>{itemLabel(item)}</strong>
                    <p><MapPin size={13} /> {item.field?.name || item.booking.village || t("farmer.fieldNotSet")}</p>
                    <p><CalendarDays size={13} /> {dateLabel(item.dateValue)} {item.job && `· ${formatTime(item.dateValue, lang)}`}</p>
                  </div>
                  <div className="farmer-booking-card__status">
                    <span>{tEnum(t, item.status)}</span>
                    <button type="button" onClick={() => setSelected(item)}>{t("farmer.viewDetails")}</button>
                  </div>
                </article>
              ))}
          </div>
        )}
        {selected && (
          <div className="farmer-booking-details">
            <button type="button" aria-label={t("common.close")} onClick={() => setSelected(null)}>
              <X size={16} />
            </button>
            <strong>{itemLabel(selected)}</strong>
            <p>{selected.field?.name || selected.booking.village || t("farmer.fieldNotSet")}</p>
            <p>{dateLabel(selected.dateValue)} {selected.job && formatTime(selected.dateValue, lang)}</p>
            <p>{selected.booking.notes || t("farmer.noNotes")}</p>
          </div>
        )}
      </div>

      <div className="farmer-panel farmer-activity">
        <SectionHeading eyebrow={t("farmer.liveTimeline")} title={t("farmer.recentActivity")} />
        {view.activities.length === 0 ? (
          <EmptyState icon={Leaf} title={t("farmer.noActivity")} description={t("farmer.noActivitySub")} />
        ) : (
          <div className="farmer-timeline">
            {view.activities.map((activity) => (
              <div key={activity.id}>
                <span />
                <p>
                  <strong>{t(activity.titleKey)}</strong>
                  <small>
                    {activity.detailCode
                      ? tEnum(t, activity.detailCode)
                      : activity.detailFallbackKey
                        ? t(activity.detailFallbackKey)
                        : activity.detailRaw}
                  </small>
                </p>
                <time>{formatDate(activity.date, { hour: "numeric", minute: "2-digit" }, lang)}</time>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
