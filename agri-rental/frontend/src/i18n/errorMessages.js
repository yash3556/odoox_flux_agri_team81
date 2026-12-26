import i18n from "./index";

function translateValidationItem(item) {
  const loc = Array.isArray(item?.loc) ? item.loc.filter((p) => p !== "body") : [];
  const fieldKey = loc[loc.length - 1] || "";
  const fieldLabel = fieldKey
    ? i18n.t(`fields.${fieldKey}`, { defaultValue: fieldKey.replaceAll("_", " ") })
    : "";
  const errType = String(item?.type || "");
  const ctx = item?.ctx || {};
  let reason = i18n.t("validation.invalid");
  if (errType === "missing") reason = i18n.t("validation.required");
  else if (errType.includes("enum") || errType.includes("literal")) reason = i18n.t("validation.invalidOption");
  else if (errType.includes("string_too_short") && ctx.min_length != null) {
    reason = i18n.t("validation.minLength", { count: ctx.min_length });
  } else if (errType.includes("string_too_long") && ctx.max_length != null) {
    reason = i18n.t("validation.maxLength", { count: ctx.max_length });
  } else if (errType.includes("greater_than")) {
    reason = i18n.t("validation.greaterThan", { value: ctx.gt ?? ctx.ge ?? 0 });
  } else if (errType.includes("less_than")) {
    reason = i18n.t("validation.lessThan", { value: ctx.lt ?? ctx.le ?? 0 });
  } else if (errType.includes("int") || errType.includes("float") || errType.includes("decimal")) {
    reason = i18n.t("validation.invalidNumber");
  } else if (errType.includes("date") || errType.includes("time")) {
    reason = i18n.t("validation.invalidDate");
  }
  return fieldLabel ? `${fieldLabel}: ${reason}` : reason;
}

// Never display raw backend detail.message; translate detail.code or return a translated fallback.
export function translateApiError(body, status) {
  if (body && typeof body === "object") {
    const code = body?.detail?.code;
    if (code) {
      const translated = i18n.t(`errors.${code}`, { defaultValue: "" });
      if (translated) return translated;
      return i18n.t("errors.UNKNOWN");
    }
    if (Array.isArray(body.detail)) {
      const parts = body.detail.map(translateValidationItem).filter(Boolean);
      return parts.length ? parts.join("; ") : i18n.t("errors.VALIDATION_ERROR");
    }
  }
  if (status === 401) return i18n.t("errors.UNAUTHENTICATED");
  if (status === 403) return i18n.t("errors.FORBIDDEN");
  if (status === 404) return i18n.t("errors.RECORD_NOT_FOUND");
  if (status === 429) return i18n.t("errors.OTP_RATE_LIMIT_BUSY");
  return i18n.t("errors.UNKNOWN");
}
