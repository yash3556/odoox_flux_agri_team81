import { useTranslation } from "react-i18next";
import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "./AuthContext";

function defaultRouteFor(role) {
  if (role === "farmer") return "/app/farmer";
  if (role === "owner") return "/owner";
  if (role === "operator") return "/operator";
  return "/app";
}

export default function ProtectedRoute({ allowedRoles }) {
  const { isAuthenticated, loading, user } = useAuth();
  const { t } = useTranslation();
  const location = useLocation();

  if (loading) {
    return <div className="page-loading">{t("layout.checkingSession")}</div>;
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  if (allowedRoles && !allowedRoles.includes(user?.role)) {
    return <Navigate to={defaultRouteFor(user?.role)} replace />;
  }
  return <Outlet />;
}
