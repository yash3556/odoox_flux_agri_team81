import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./auth/AuthContext";
import ProtectedRoute from "./auth/ProtectedRoute";
import AppLayout from "./components/AppLayout";
import LandingPage from "./components/LandingPage";
import LoginPage from "./components/LoginPage";
import DashboardOverview from "./components/DashboardOverview";
import FarmersScreen from "./screens/FarmersScreen";
import BookingsScreen from "./screens/BookingsScreen";
import SchedulingScreen from "./screens/SchedulingScreen";
import JobsScreen from "./screens/JobsScreen";
import BillingScreen from "./screens/BillingScreen";
import NotificationsScreen from "./screens/NotificationsScreen";
import IncidentScreen from "./screens/IncidentScreen";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route path="/app" element={<AppLayout />}>
              <Route index element={<DashboardOverview />} />
              <Route path="farmers" element={<FarmersScreen />} />
              <Route path="bookings" element={<BookingsScreen />} />
              <Route path="scheduling" element={<SchedulingScreen />} />
              <Route path="jobs" element={<JobsScreen />} />
              <Route path="billing" element={<BillingScreen />} />
              <Route path="notifications" element={<NotificationsScreen />} />
              <Route path="incidents" element={<IncidentScreen />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
