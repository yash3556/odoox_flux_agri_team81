// Translates known backend enum strings (statuses, machine types, payment methods)
// without altering proper names, IDs, or registration numbers.
export function tEnum(t, raw) {
  if (raw == null || raw === "") return "";
  const str = String(raw).trim();
  const key = str.toLowerCase().replace(/[\s-]+/g, "_");
  const translated = t(`status.${key}`, { defaultValue: "" });
  if (translated) return translated;
  return str.replaceAll("_", " ");
}

export function tLocaleDate(lang) {
  return lang === "hi" ? "hi-IN" : "en-IN";
}
