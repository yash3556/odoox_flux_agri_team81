import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./auth/AuthContext";
import ProtectedRoute from "./auth/ProtectedRoute";
import AppLayout from "./components/AppLayout";
import LandingPage from "./components/LandingPage";
import LoginPage from "./components/LoginPage";
import DashboardOverview from "./components/DashboardOverview";
import FarmerDashboard from "./components/FarmerDashboard";
import FarmerProfilePage from "./components/farmer/ProfilePage";
import FarmerFieldsPage from "./components/farmer/FieldsPage";
import FarmerFieldDetailsPage from "./components/farmer/FieldDetailsPage";
import FarmersScreen from "./screens/FarmersScreen";
import VillagesScreen from "./screens/VillagesScreen";
import BookingsScreen from "./screens/BookingsScreen";
import SchedulingScreen from "./screens/SchedulingScreen";
import MachineryScreen from "./screens/MachineryScreen";
import OperatorsScreen from "./screens/OperatorsScreen";
import JobsScreen from "./screens/JobsScreen";
import ToolsInventoryScreen from "./screens/ToolsInventoryScreen";
import FuelScreen from "./screens/FuelScreen";
import MaintenanceScreen from "./screens/MaintenanceScreen";
import IncidentScreen from "./screens/IncidentScreen";
import BillingScreen from "./screens/BillingScreen";
import PaymentsScreen from "./screens/PaymentsScreen";
import ExpensesScreen from "./screens/ExpensesScreen";
import SubsidiesScreen from "./screens/SubsidiesScreen";
import PayrollScreen from "./screens/PayrollScreen";
import LoansScreen from "./screens/LoansScreen";
import NotificationsScreen from "./screens/NotificationsScreen";
import SettingsScreen from "./screens/SettingsScreen";
import PublicInvoiceScreen from "./screens/PublicInvoiceScreen";
import OwnerOverviewScreen from "./screens/OwnerOverviewScreen";
import OperatorDashboardScreen from "./screens/OperatorDashboardScreen";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/invoice/:token" element={<PublicInvoiceScreen />} />

          {/* Admin & Staff workspace */}
          <Route element={<ProtectedRoute allowedRoles={["admin", "staff"]} />}>
            <Route path="/app" element={<AppLayout />}>
              <Route index element={<DashboardOverview />} />
              <Route path="farmers" element={<FarmersScreen />} />
              <Route path="villages" element={<VillagesScreen />} />
              <Route path="bookings" element={<BookingsScreen />} />
              <Route path="scheduling" element={<SchedulingScreen />} />
              <Route path="machinery" element={<MachineryScreen />} />
              <Route path="operators" element={<OperatorsScreen />} />
              <Route path="jobs" element={<JobsScreen />} />
              <Route path="tools" element={<ToolsInventoryScreen />} />
              <Route path="fuel" element={<FuelScreen />} />
              <Route path="maintenance" element={<MaintenanceScreen />} />
              <Route path="incidents" element={<IncidentScreen />} />
              <Route path="billing" element={<BillingScreen />} />
              <Route path="payments" element={<PaymentsScreen />} />
              <Route path="expenses" element={<ExpensesScreen />} />
              <Route path="subsidies" element={<SubsidiesScreen />} />
              <Route path="payroll" element={<PayrollScreen />} />
              <Route path="loans" element={<LoansScreen />} />
              <Route path="notifications" element={<NotificationsScreen />} />
              <Route path="reports" element={<OwnerOverviewScreen section="overview" />} />
              <Route path="settings" element={<SettingsScreen />} />
            </Route>
          </Route>

          {/* Dedicated Owner read-only workspace */}
          <Route element={<ProtectedRoute allowedRoles={["owner", "admin"]} />}>
            <Route path="/owner" element={<AppLayout />}>
              <Route index element={<OwnerOverviewScreen section="overview" />} />
              <Route path="pnl" element={<OwnerOverviewScreen section="pnl" />} />
              <Route path="machinery" element={<OwnerOverviewScreen section="machinery" />} />
              <Route path="receivables" element={<PaymentsScreen />} />
              <Route path="expenses" element={<ExpensesScreen />} />
              <Route path="payroll" element={<PayrollScreen />} />
              <Route path="loans" element={<LoansScreen />} />
              <Route path="subsidies" element={<SubsidiesScreen />} />
            </Route>
          </Route>

          {/* Dedicated Operator mobile-first workspace */}
          <Route element={<ProtectedRoute allowedRoles={["operator"]} />}>
            <Route path="/operator" element={<AppLayout />}>
              <Route index element={<OperatorDashboardScreen />} />
              <Route path="jobs" element={<OperatorDashboardScreen />} />
              <Route path="fuel" element={<FuelScreen />} />
              <Route path="incidents" element={<IncidentScreen />} />
              <Route path="alerts" element={<MaintenanceScreen />} />
              <Route path="wages" element={<PayrollScreen />} />
            </Route>
          </Route>

          {/* Existing uncommitted Farmer portal preserved pending explicit approval */}
          <Route element={<ProtectedRoute allowedRoles={["farmer"]} />}>
            <Route path="/app/farmer" element={<AppLayout />}>
              <Route index element={<FarmerDashboard />} />
              <Route path="profile" element={<FarmerProfilePage />} />
              <Route path="fields" element={<FarmerFieldsPage />} />
              <Route path="fields/:fieldId" element={<FarmerFieldDetailsPage />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
