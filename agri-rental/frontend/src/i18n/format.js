import i18n from "./index";

export function intlLocale(lang = i18n.language) {
  if (!lang) return "en-IN";
  if (lang.startsWith("hi")) return "hi-IN";
  if (lang.startsWith("ur")) return "ur-PK";
  if (lang.startsWith("ks")) return "ks-IN";
  if (lang.startsWith("sd")) return "sd-IN";
  return `${lang}-IN`;
}

export function formatMoney(paise, { lang = i18n.language, decimals = 0 } = {}) {
  const num = (Number(paise) || 0) / 100;
  return new Intl.NumberFormat(intlLocale(lang), {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export function formatNumber(value, { lang = i18n.language, maximumFractionDigits = 2 } = {}) {
  return new Intl.NumberFormat(intlLocale(lang), { maximumFractionDigits }).format(Number(value) || 0);
}

export function formatDate(value, options = {}, lang = i18n.language) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(intlLocale(lang), {
    day: "numeric",
    month: "short",
    year: "numeric",
    ...options,
  }).format(date);
}

export function formatTime(value, options = {}, lang = i18n.language) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(intlLocale(lang), {
    hour: "numeric",
    minute: "2-digit",
    ...options,
  }).format(date);
}

export function formatDateTime(value, lang = i18n.language) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(intlLocale(lang), {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Asia/Kolkata",
  }).format(date);
}
