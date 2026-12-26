import { useEffect, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { requestOtp } from "../api";
import { Button, ErrorBanner } from "./ui";

export default function LoginPage() {
  const { login, loginWithOtp, isAuthenticated, loading } = useAuth();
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
    document.title = "Staff login · Dharti";
  }, []);

  if (!loading && isAuthenticated) {
    return <Navigate to="/app" replace />;
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await login(phone.trim(), password);
      navigate(
        location.state?.from?.pathname ||
          (response.user?.role === "farmer" ? "/app/farmer" : "/app"),
        { replace: true },
      );
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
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
  }

  return (
    <main className="login-page">
      <Link className="brand" to="/">
        <span className="brand-mark">D</span>
        <span>Dharti</span>
      </Link>
      <section className="login-card">
        <p className="eyebrow">{mode === "staff" ? "Admin and staff access" : "Farmer access"}</p>
        <h1>Welcome back</h1>
        <div className="login-mode-switch">
          <button type="button" className={mode === "staff" ? "active" : ""} onClick={() => setMode("staff")}>Staff login</button>
          <button type="button" className={mode === "farmer" ? "active" : ""} onClick={() => setMode("farmer")}>Farmer login</button>
        </div>
        <p>{mode === "staff" ? "Sign in with the staff account configured by your administrator." : "Verify your registered mobile number with a one-time code."}</p>
        <ErrorBanner message={error} />
        {mode === "staff" ? <form onSubmit={submit}>
          <label>
            Phone number
            <input
              required
              minLength={10}
              maxLength={20}
              autoComplete="username"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
            />
          </label>
          <label>
            Password
            <input
              required
              type="password"
              minLength={1}
              maxLength={128}
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          <Button disabled={busy} type="submit">
            {busy ? "Signing in..." : "Sign in"}
          </Button>
        </form> : !otpSent ? (
          <form onSubmit={sendOtp}>
            <label>
              Registered mobile number
              <input required minLength={10} maxLength={20} autoComplete="tel" value={phone} onChange={(event) => setPhone(event.target.value)} />
            </label>
            <Button disabled={busy} type="submit">{busy ? "Sending..." : "Send OTP"}</Button>
          </form>
        ) : (
          <form onSubmit={verifyFarmerOtp}>
            <label>
              6-digit OTP
              <input required pattern="[0-9]{6}" inputMode="numeric" value={code} onChange={(event) => setCode(event.target.value)} />
            </label>
            <Button disabled={busy} type="submit">{busy ? "Verifying..." : "Verify and continue"}</Button>
          </form>
        )}
        <p className="login-note">
          Farmer login uses the registered mobile number and demo OTP shown by the backend.
        </p>
      </section>
    </main>
  );
}
