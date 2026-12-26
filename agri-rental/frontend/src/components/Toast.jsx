import { createContext, useCallback, useContext, useState } from "react";
import { useTranslation } from "react-i18next";
import { CheckCircle2, X } from "lucide-react";

const ToastContext = createContext({ notify: () => {} });

export function ToastProvider({ children }) {
  const { t } = useTranslation();
  const [toasts, setToasts] = useState([]);

  const dismiss = useCallback((id) => {
    setToasts((curr) => curr.filter((t) => t.id !== id));
  }, []);

  const notify = useCallback((message, tone = "success") => {
    const id = `${Date.now()}-${Math.random()}`;
    setToasts((curr) => [...curr, { id, message, tone }]);
    setTimeout(() => dismiss(id), 3500);
  }, [dismiss]);

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div className="dh-toast-stack" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className={`dh-toast dh-toast--${toast.tone}`}>
            <CheckCircle2 size={16} aria-hidden="true" />
            <span>{toast.message}</span>
            <button type="button" aria-label={t("layout.dismiss")} onClick={() => dismiss(toast.id)}>
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
