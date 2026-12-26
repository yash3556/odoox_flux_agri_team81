import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { requestOtp } from "../api";
import Logo from "./Logo";
import { LanguagePicker, ThemeToggle } from "./ThemeControls";
import { Button, ErrorBanner } from "./ui";

export default function LoginPage() {
  const { login, loginWithOtp, isAuthenticated, loading, user } = useAuth();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [mode, setMode] = useState("staff");
  const [otpSent, setOtpSent] = useState(false);
  const [code, setCode] = useState("");

  useEffect(() => {
    document.title = mode === "farmer" ? t("layout.titleFarmer") : t("layout.titleStaff");
  }, [mode, i18n.language, t]);

  if (!loading && isAuthenticated) {
    const dest =
      user?.role === "farmer"
        ? "/app/farmer"
        : user?.role === "owner"
          ? "/owner"
          : user?.role === "operator"
            ? "/operator"
            : "/app";
    return <Navigate to={dest} replace />;
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await login(phone.trim(), password);
      const role = response.user?.role;
      const fallback =
        role === "farmer"
          ? "/app/farmer"
          : role === "owner"
            ? "/owner"
            : role === "operator"
              ? "/operator"
              : "/app";
      navigate(location.state?.from?.pathname || fallback, { replace: true });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function sendOtp(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await requestOtp(phone.trim());
      setOtpSent(true);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function verifyFarmerOtp(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await loginWithOtp(phone.trim(), code);
      navigate(location.state?.from?.pathname || "/app/farmer", { replace: true });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="login-page">
      <div style={{ position: "absolute", top: 20, insetInline: 24, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
        <Link className="brand" to="/" style={{ position: "static" }}>
          <Logo size={36} showText subtitle="Agri Rentals" />
        </Link>
        <div className="dh-topbar-controls">
          <LanguagePicker />
          <ThemeToggle compact />
        </div>
      </div>

      <section className="login-card">
        <p className="eyebrow">{mode === "staff" ? t("auth.staffAccess") : t("auth.farmerAccess")}</p>
        <h1>{t("auth.welcomeBack")}</h1>
        <div className="login-mode-switch">
          <button type="button" className={mode === "staff" ? "active" : ""} onClick={() => setMode("staff")}>{t("auth.staffLogin")}</button>
          <button type="button" className={mode === "farmer" ? "active" : ""} onClick={() => setMode("farmer")}>{t("auth.farmerLogin")}</button>
        </div>
        <p>{mode === "staff" ? t("auth.staffSubtitle") : t("auth.farmerSubtitle")}</p>
        <ErrorBanner message={error} />
        {mode === "staff" ? (
          <form onSubmit={submit}>
            <label>
              {t("auth.phone")}
              <input required minLength={10} maxLength={20} autoComplete="username" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </label>
            <label>
              {t("auth.password")}
              <input required type="password" minLength={1} maxLength={128} autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </label>
            <Button disabled={busy} type="submit">{busy ? t("auth.signingIn") : t("auth.signIn")}</Button>
          </form>
        ) : !otpSent ? (
          <form onSubmit={sendOtp}>
            <label>
              {t("auth.mobile")}
              <input required minLength={10} maxLength={20} autoComplete="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </label>
            <Button disabled={busy} type="submit">{busy ? t("auth.sending") : t("auth.sendOtp")}</Button>
          </form>
        ) : (
          <form onSubmit={verifyFarmerOtp}>
            <label>
              {t("auth.otpLabel")}
              <input required pattern="[0-9]{6}" inputMode="numeric" value={code} onChange={(e) => setCode(e.target.value)} />
            </label>
            <Button disabled={busy} type="submit">{busy ? t("auth.verifying") : t("auth.verifyContinue")}</Button>
          </form>
        )}
        <p className="login-note">{t("auth.loginNote")}</p>
      </section>
    </main>
  );
}
