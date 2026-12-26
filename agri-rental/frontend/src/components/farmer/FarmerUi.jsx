import { useTranslation } from "react-i18next";
import { AlertCircle, CheckCircle2, X } from "lucide-react";

export function Toast({ toast, onClose }) {
  const { t } = useTranslation();
  if (!toast) return null;
  const isError = toast.type === "error";
  return (
    <div className={`farmer-toast farmer-toast--${toast.type}`} role={isError ? "alert" : "status"}>
      {isError ? <AlertCircle size={19} /> : <CheckCircle2 size={19} />}
      <span>{toast.message}</span>
      <button type="button" aria-label={t("farmerPages.closeNotification")} onClick={onClose}>
        <X size={17} />
      </button>
    </div>
  );
}

export function ConfirmDialog({ title, description, confirmLabel, busy, onConfirm, onCancel }) {
  const { t } = useTranslation();
  return (
    <div className="farmer-dialog-backdrop" role="presentation">
      <section className="farmer-dialog" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
        <h2 id="confirm-title">{title}</h2>
        <p>{description}</p>
        <div>
          <button type="button" className="farmer-button farmer-button--ghost" onClick={onCancel}>
            {t("common.cancel")}
          </button>
          <button type="button" className="farmer-button farmer-button--danger" disabled={busy} onClick={onConfirm}>
            {busy ? t("farmerPages.deleting") : confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}

export function PageSkeleton() {
  const { t } = useTranslation();
  return (
    <div className="farmer-page-skeleton" aria-label={t("farmerPages.loadingPage")}>
      <div className="skeleton skeleton--page-heading" />
      <div className="skeleton skeleton--page-card" />
      <div className="skeleton skeleton--page-card" />
    </div>
  );
}

export function PageError({ message, onRetry }) {
  const { t } = useTranslation();
  return (
    <div className="farmer-page-error" role="alert">
      <AlertCircle size={22} />
      <div>
        <strong>{t("farmerPages.loadErrorTitle")}</strong>
        <p>{message}</p>
      </div>
      <button type="button" onClick={onRetry}>{t("farmerPages.tryAgain")}</button>
    </div>
  );
}
