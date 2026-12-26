import { apiRequest } from "./client";

// Farmers list & update
export const listFarmers = (token, { search = "", village = "", page = 1, pageSize = 50 } = {}) => {
  const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
  if (search) params.set("search", search);
  if (village) params.set("village", village);
  return apiRequest(`/api/v1/farmers?${params}`, { token });
};
export const updateFarmer = (token, id, body) => apiRequest(`/api/v1/farmers/${id}`, { method: "PATCH", token, body });

// Villages
export const listVillages = (token, search = "") => apiRequest(`/api/v1/villages${search ? `?search=${encodeURIComponent(search)}` : ""}`, { token });
export const createVillage = (token, body) => apiRequest("/api/v1/villages", { method: "POST", token, body });
export const updateVillage = (token, id, body) => apiRequest(`/api/v1/villages/${id}`, { method: "PATCH", token, body });

// Settings & Rates
export const getSettings = (token) => apiRequest("/api/v1/settings", { token });
export const updateSettings = (token, body) => apiRequest("/api/v1/settings", { method: "PATCH", token, body });
export const listServiceRates = (token) => apiRequest("/api/v1/settings/rates", { token });
export const saveServiceRate = (token, rentalType, body) => apiRequest(`/api/v1/settings/rates/${rentalType}`, { method: "PUT", token, body });

// Users & Audit
export const listUsers = (token, role = "") => apiRequest(`/api/v1/users${role ? `?role=${role}` : ""}`, { token });
export const createUser = (token, body) => apiRequest("/api/v1/users", { method: "POST", token, body });
export const updateUser = (token, id, body) => apiRequest(`/api/v1/users/${id}`, { method: "PATCH", token, body });
export const listAuditLogs = (token) => apiRequest("/api/v1/audit-logs", { token });

// Machines (CRUD & detail)
export const createMachine = (token, body) => apiRequest("/api/v1/machines", { method: "POST", token, body });
export const getMachineDetail = (token, id) => apiRequest(`/api/v1/machines/${id}`, { token });
export const updateMachine = (token, id, body) => apiRequest(`/api/v1/machines/${id}`, { method: "PATCH", token, body });
export const deactivateMachine = (token, id) => apiRequest(`/api/v1/machines/${id}/deactivate`, { method: "POST", token });

// Operators (CRUD & detail & shifts & me)
export const createOperator = (token, body) => apiRequest("/api/v1/operators", { method: "POST", token, body });
export const getOperatorDetail = (token, id) => apiRequest(`/api/v1/operators/${id}`, { token });
export const getOperatorShifts = (token, id) => apiRequest(`/api/v1/operators/${id}/shifts`, { token });
export const updateOperator = (token, id, body) => apiRequest(`/api/v1/operators/${id}`, { method: "PATCH", token, body });
export const setOperatorShifts = (token, id, shifts) => apiRequest(`/api/v1/operators/${id}/shifts`, { method: "PUT", token, body: { shifts } });
export const addOperatorLeave = (token, id, body) => apiRequest(`/api/v1/operators/${id}/leave`, { method: "POST", token, body });
export const updateOperatorLeave = (token, operatorId, leaveId, body) => apiRequest(`/api/v1/operators/${operatorId}/leave/${leaveId}`, { method: "PATCH", token, body });
export const deleteOperatorLeave = (token, operatorId, leaveId) => apiRequest(`/api/v1/operators/${operatorId}/leave/${leaveId}`, { method: "DELETE", token });
export const getOperatorMeDashboard = (token) => apiRequest("/api/v1/operators/me/dashboard", { token });

// Scheduling travel times update
export const setTravelTime = (token, fromVillage, toVillage, travelMinutes) =>
  apiRequest(`/api/v1/village-travel-times/${encodeURIComponent(fromVillage)}/${encodeURIComponent(toVillage)}`, {
    method: "PUT", token, body: { travel_minutes: travelMinutes },
  });

// Billing & Payments
export const adjustBill = (token, id, body) => apiRequest(`/api/v1/billing/bills/${id}`, { method: "PATCH", token, body });
export const issueBill = (token, id) => apiRequest(`/api/v1/billing/bills/${id}/issue`, { method: "POST", token });
export const recordPayment = (token, billId, body) => apiRequest(`/api/v1/billing/bills/${billId}/payments`, { method: "POST", token, body });
export const listPayments = (token, opts = "") => {
  if (typeof opts === "string") {
    return apiRequest(`/api/v1/billing/payments${opts ? `?bill_id=${opts}` : ""}`, { token });
  }
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(opts || {})) {
    if (v) params.set(k, v);
  }
  const qs = params.size ? `?${params}` : "";
  return apiRequest(`/api/v1/billing/payments${qs}`, { token });
};
export const getReceivables = (token) => apiRequest("/api/v1/billing/receivables", { token });
export const sendPaymentReminder = (token, billId) => apiRequest(`/api/v1/billing/bills/${billId}/reminder`, { method: "POST", token });
export const fetchInvoiceHtml = (token, billId) => apiRequest(`/api/v1/billing/bills/${billId}/receipt`, { token });
export const fetchMyInvoiceHtml = (token, billId) => apiRequest(`/api/v1/billing/me/bills/${billId}/receipt`, { token });
export const submitMyPaymentClaim = (token, billId, body) => apiRequest(`/api/v1/billing/me/bills/${billId}/payment-claim`, { method: "POST", token, body });
export const fetchPaymentReceiptHtml = (token, paymentId) => apiRequest(`/api/v1/billing/payments/${paymentId}/receipt`, { token });
export const verifyPaymentClaim = (token, paymentId) => apiRequest(`/api/v1/billing/payments/${paymentId}/verify`, { method: "POST", token });
export const rejectPaymentClaim = (token, paymentId) => apiRequest(`/api/v1/billing/payments/${paymentId}/reject`, { method: "POST", token });
export const generatePaymentLink = (token, billId) => apiRequest(`/api/v1/billing/bills/${billId}/payment-link`, { method: "POST", token });
export const revokePaymentLinks = (token, billId) => apiRequest(`/api/v1/billing/bills/${billId}/payment-link`, { method: "DELETE", token });
export const getPublicInvoice = (invoiceToken) => apiRequest(`/api/v1/billing/public/invoices/${encodeURIComponent(invoiceToken)}`);
export const fetchPublicInvoiceHtml = (invoiceToken) => apiRequest(`/api/v1/billing/public/invoices/${encodeURIComponent(invoiceToken)}/receipt`);
export const createPublicPaymentOrder = (invoiceToken, amountPaise) => apiRequest(`/api/v1/billing/public/invoices/${encodeURIComponent(invoiceToken)}/order`, { method: "POST", body: { amount_paise: amountPaise } });
export const verifyPublicPayment = (invoiceToken, body) => apiRequest(`/api/v1/billing/public/invoices/${encodeURIComponent(invoiceToken)}/verify`, { method: "POST", body });

// Subsidies
export const listSubsidySchemes = (token) => apiRequest("/api/v1/subsidies/schemes", { token });
export const createSubsidyScheme = (token, body) => apiRequest("/api/v1/subsidies/schemes", { method: "POST", token, body });
export const listSubsidyApplications = (token) => apiRequest("/api/v1/subsidies/applications", { token });
export const createSubsidyApplication = (token, body) => apiRequest("/api/v1/subsidies/applications", { method: "POST", token, body });
export const updateSubsidyApplication = (token, id, body) => apiRequest(`/api/v1/subsidies/applications/${id}`, { method: "PATCH", token, body });

// Finance (Expenses, Attendance, Payroll, Loans)
export const listExpenses = (token) => apiRequest("/api/v1/finance/expenses", { token });
export const createExpense = (token, body) => apiRequest("/api/v1/finance/expenses", { method: "POST", token, body });
export const listAttendance = (token, operatorId = "") => apiRequest(`/api/v1/finance/attendance${operatorId ? `?operator_id=${operatorId}` : ""}`, { token });
export const markAttendance = (token, body) => apiRequest("/api/v1/finance/attendance", { method: "POST", token, body });
export const listPayroll = (token, operatorId = "") => apiRequest(`/api/v1/finance/payroll${operatorId ? `?operator_id=${operatorId}` : ""}`, { token });
export const createPayroll = (token, body) => apiRequest("/api/v1/finance/payroll", { method: "POST", token, body });
export const listLoans = (token) => apiRequest("/api/v1/finance/loans", { token });
export const createLoan = (token, body) => apiRequest("/api/v1/finance/loans", { method: "POST", token, body });
export const payLoanEmi = (token, loanId) => apiRequest(`/api/v1/finance/loans/${loanId}/pay-emi`, { method: "POST", token });

// Tools
export const listTools = (token) => apiRequest("/api/v1/tools", { token });
export const createTool = (token, body) => apiRequest("/api/v1/tools", { method: "POST", token, body });
export const listToolCheckouts = (token) => apiRequest("/api/v1/tools/checkouts", { token });
export const checkoutTool = (token, body) => apiRequest("/api/v1/tools/checkouts", { method: "POST", token, body });
export const returnTool = (token, checkoutId, body) => apiRequest(`/api/v1/tools/checkouts/${checkoutId}/return`, { method: "POST", token, body });

// Maintenance & Incidents
export const listMaintenance = (token) => apiRequest("/api/v1/maintenance", { token });
export const listMaintenanceAlerts = (token) => apiRequest("/api/v1/maintenance/alerts", { token });
export const createMaintenance = (token, body) => apiRequest("/api/v1/maintenance", { method: "POST", token, body });
export const updateMaintenance = (token, id, body) => apiRequest(`/api/v1/maintenance/${id}`, { method: "PATCH", token, body });
export const listIncidents = (token) => apiRequest("/api/v1/incidents", { token });
export const createIncident = (token, body) => apiRequest("/api/v1/incidents", { method: "POST", token, body });
export const updateIncident = (token, id, body) => apiRequest(`/api/v1/incidents/${id}`, { method: "PATCH", token, body });

// Analytics
export const getAdminSummary = (token) => apiRequest("/api/v1/analytics/admin-summary", { token });
export const getOwnerOverview = (token) => apiRequest("/api/v1/analytics/owner-overview", { token });
