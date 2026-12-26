export function localToday() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60_000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

export function formatDate(value) {
  if (!value) return "Not set";
  return new Date(`${value}T00:00:00`).toLocaleDateString();
}

export function formatDateTime(value) {
  if (!value) return "Not set";
  return new Date(value).toLocaleString();
}

export function formatTime(value) {
  if (!value) return "Not set";
  return new Date(value).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function toKolkataIso(value) {
  if (!value) return value;
  return `${value}:00+05:30`;
}
