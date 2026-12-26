import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { tEnum } from "../i18n/helpers";

export function Button({ children, variant = "primary", ...props }) {
  return (
    <button className={`button button--${variant}`} {...props}>
      {children}
    </button>
  );
}

export function Card({ children, className = "" }) {
  return <section className={`card ${className}`}>{children}</section>;
}

export function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <header className="page-header">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {actions && <div className="page-header__actions">{actions}</div>}
    </header>
  );
}

export function StatusBadge({ children, tone = "neutral" }) {
  const { t } = useTranslation();
  const content = typeof children === "string" ? tEnum(t, children) : children;
  return <span className={`status status--${tone}`}>{content}</span>;
}

export function EmptyState({ title, description, action }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      <p>{description}</p>
      {action}
    </div>
  );
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return <div className="error-banner" role="alert">{message}</div>;
}

export function LoadingState({ label }) {
  const { t } = useTranslation();
  return <div className="loading-state">{label || t("common.loading")}</div>;
}

export function BackToApp() {
  const { t } = useTranslation();
  return <Link className="text-link" to="/app">{t("common.backToDashboard")}</Link>;
}
