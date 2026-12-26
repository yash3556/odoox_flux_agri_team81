import { useTranslation } from "react-i18next";
import { ChevronRight } from "lucide-react";

export function DashboardSkeleton() {
  const { t } = useTranslation();
  return (
    <div className="farmer-dashboard__skeleton" aria-label={t("farmerPages.loadingDashboard")}>
      <div className="skeleton skeleton--welcome" />
      <div className="farmer-dashboard__stats">
        {[0, 1, 2, 3].map((item) => (
          <div className="skeleton skeleton--card" key={item} />
        ))}
      </div>
      <div className="skeleton skeleton--panel" />
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description }) {
  return (
    <div className="farmer-empty-state">
      <span><Icon size={22} /></span>
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, tone, active, onClick }) {
  return (
    <button
      className={`farmer-stat-card farmer-stat-card--${tone}${active ? " active" : ""}`}
      type="button"
      onClick={onClick}
    >
      <span className="farmer-stat-card__icon"><Icon size={20} /></span>
      <span><small>{label}</small><strong>{value}</strong></span>
      <ChevronRight size={18} />
    </button>
  );
}

export function SectionHeading({ eyebrow, title, action }) {
  return (
    <div className="farmer-section-heading">
      <div>
        {eyebrow && <span>{eyebrow}</span>}
        <h2>{title}</h2>
      </div>
      {action}
    </div>
  );
}
