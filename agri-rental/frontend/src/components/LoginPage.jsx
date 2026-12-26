import { useEffect, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { Button, ErrorBanner } from "./ui";

export default function LoginPage() {
  const { login, isAuthenticated, loading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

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
      await login(phone.trim(), password);
      navigate(location.state?.from?.pathname || "/app", { replace: true });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="login-page">
      <Link className="brand" to="/">
        <span className="brand-mark">D</span>
        <span>Dharti</span>
      </Link>
      <section className="login-card">
        <p className="eyebrow">Admin and staff access</p>
        <h1>Welcome back</h1>
        <p>Sign in with the staff account configured by your administrator.</p>
        <ErrorBanner message={error} />
        <form onSubmit={submit}>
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
        </form>
        <p className="login-note">
          Dedicated operator login is not available in the current backend.
        </p>
      </section>
    </main>
  );
}
