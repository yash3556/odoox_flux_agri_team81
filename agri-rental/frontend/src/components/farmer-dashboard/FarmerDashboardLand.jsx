import { useTranslation } from "react-i18next";
import { Bell, ChevronRight, MapPin, Plus, Sprout } from "lucide-react";

import { tEnum } from "../../i18n/helpers";
import { formatDate } from "./FarmerDashboardUtils";
import { EmptyState, SectionHeading } from "./FarmerDashboardUi";

export default function FarmerDashboardLand({ view, showAll, setShowAll, navigate }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  return (
    <section className="farmer-dashboard__grid" id="fields">
      <div className="farmer-panel">
        <SectionHeading
          eyebrow={t("farmer.registeredLand")}
          title={t("farmer.myFields")}
          action={
            <div className="farmer-section-actions">
              {view.fields.length > 4 && (
                <button className="farmer-link-button" type="button" onClick={() => setShowAll((current) => !current)}>
                  {showAll ? t("common.showLess") : t("common.viewAll")}
                  <ChevronRight size={15} />
                </button>
              )}
              <button className="farmer-link-button" type="button" onClick={() => navigate("/app/farmer/fields?action=add")}>
                {t("farmer.addField")} <Plus size={15} />
              </button>
            </div>
          }
        />
        {view.fields.length === 0 ? (
          <EmptyState icon={Sprout} title={t("farmer.noFields")} description={t("farmer.noFieldsSub")} />
        ) : (
          <div className="farmer-field-grid">
            {view.fields.slice(0, showAll ? view.fields.length : 4).map((field) => (
              <article key={field.id}>
                <span><Sprout size={18} /></span>
                <strong>{field.name}</strong>
                <p>{field.area_acres} {tEnum(t, "acre")} · {field.crop}</p>
                <small><MapPin size={12} /> {field.village}</small>
              </article>
            ))}
          </div>
        )}
      </div>

      <div className="farmer-panel" id="notifications">
        <SectionHeading eyebrow={t("farmer.latestUpdates")} title={t("farmer.notifications")} />
        {view.notifications.length === 0 ? (
          <EmptyState icon={Bell} title={t("farmer.noNotifs")} description={t("farmer.noNotifsSub")} />
        ) : (
          <div className="farmer-notification-list">
            {view.notifications.slice(0, 4).map((notification) => (
              <article key={notification.id}>
                <span><Bell size={17} /></span>
                <div>
                  <strong>{notification.event_type.replaceAll("_", " ")}</strong>
                  <p>{notification.message}</p>
                  <time>{formatDate(notification.created_at, {}, lang)}</time>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
