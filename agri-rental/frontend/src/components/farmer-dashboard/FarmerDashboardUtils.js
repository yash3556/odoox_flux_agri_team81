import { formatDate as fmtDate, formatMoney as fmtMoney, formatTime as fmtTime } from "../../i18n/format";

export const bookingRentalTypeByMachineType = {
  tractor: "tractor_rotavator",
  seed_drill: "seed_drill",
  combine_harvester: "combine_harvester",
  straw_reaper: "straw_reaper",
  small_tool: "small_tool",
};

// Format helpers delegate to the shared Intl formatter bound to active i18n language.
export function formatDate(value, options = {}, lang) {
  return fmtDate(value, options, lang);
}

export function formatTime(value, lang) {
  return fmtTime(value, {}, lang);
}

export function formatMoney(paise, lang) {
  return fmtMoney(paise, { lang, decimals: 0 });
}

function buildStats(bookings, jobs) {
  const completed = jobs.filter((job) => job.status === "completed").length;
  const activeJobs = jobs.filter((job) =>
    ["scheduled", "in_progress", "awaiting_confirmation"].includes(job.status),
  );
  const activeRequestIds = new Set(activeJobs.map((job) => job.booking_request_id));
  return {
    total: bookings.length,
    active:
      activeJobs.length +
      bookings.filter(
        (booking) => booking.status === "received" && !activeRequestIds.has(booking.id),
      ).length,
    completed,
    pending: bookings.filter((booking) => booking.status === "needs_information").length,
  };
}

function buildUpcoming(bookings, fields, jobs) {
  const jobByRequest = new Map(jobs.map((job) => [job.booking_request_id, job]));
  const now = Date.now();
  return bookings
    .map((booking) => {
      const job = jobByRequest.get(booking.id);
      const field = fields.find((item) => item.id === booking.field_id);
      const dateValue = job?.scheduled_starts_at || booking.requested_date;
      const date = dateValue ? new Date(dateValue).getTime() : 0;
      return {
        booking,
        job,
        field,
        dateValue,
        date,
        status: job?.status || booking.status,
        rentalType: booking.rental_type || null,
      };
    })
    .filter((item) => item.date >= now || item.booking.status === "needs_information")
    .sort((a, b) => a.date - b.date);
}

// Store translation keys instead of pre-translated strings so language switching updates instantly.
function buildActivities(bookings, jobs, notifications) {
  const items = [];
  bookings.forEach((booking) => {
    items.push({
      id: `booking-${booking.id}`,
      titleKey: "farmerPages.actNewBooking",
      detailCode: booking.rental_type || null,
      detailFallbackKey: "farmerPages.machineryRequest",
      date: booking.created_at,
    });
    if (booking.updated_at && booking.updated_at !== booking.created_at) {
      items.push({
        id: `booking-update-${booking.id}`,
        titleKey: "farmerPages.actBookingUpdated",
        detailCode: booking.status,
        date: booking.updated_at,
      });
    }
  });
  jobs.forEach((job) => {
    items.push({
      id: `job-${job.id}`,
      titleKey: "farmerPages.actMachineryAssigned",
      detailCode: job.rental_type,
      date: job.created_at,
    });
    if (job.completed_at) {
      items.push({
        id: `completed-${job.id}`,
        titleKey: "farmerPages.actRentalCompleted",
        detailCode: job.rental_type,
        date: job.completed_at,
      });
    }
  });
  notifications.forEach((notification) => {
    items.push({
      id: `notification-${notification.id}`,
      titleKey: "farmerPages.actNotification",
      detailRaw: notification.event_type.replaceAll("_", " "),
      date: notification.created_at,
    });
  });
  return items
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
    .slice(0, 6);
}

export function buildDashboardView(dashboard, filter) {
  const profile = dashboard?.farmer;
  const fields = dashboard?.fields || [];
  const bookings = dashboard?.bookings || [];
  const jobs = dashboard?.jobs || [];
  const bills = dashboard?.bills || [];
  const notifications = dashboard?.notifications || [];
  const machines = dashboard?.machines || [];
  const upcoming = buildUpcoming(bookings, fields, jobs);
  const filteredUpcoming = upcoming.filter((item) => {
    if (filter === "pending") return item.booking.status === "needs_information";
    if (filter === "active") return item.booking.status === "received" || item.job?.status !== "completed";
    if (filter === "completed") return item.job?.status === "completed";
    return true;
  });
  return {
    profile,
    fields,
    bookings,
    jobs,
    bills,
    notifications,
    machines,
    stats: buildStats(bookings, jobs),
    upcoming,
    filteredUpcoming,
    activities: buildActivities(bookings, jobs, notifications),
  };
}
