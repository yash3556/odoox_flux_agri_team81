import { Globe, Moon, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useTheme } from "../theme/ThemeContext";
import { LANGUAGES } from "../i18n/languages";
import { changeLanguage } from "../i18n";

export function ThemeToggle({ compact = false }) {
  const { theme, toggleTheme } = useTheme();
  const { t } = useTranslation();
  const isDark = theme === "dark";

  return (
    <button
      type="button"
      className="dh-control-btn"
      onClick={toggleTheme}
      aria-label={isDark ? t("common.lightMode") : t("common.darkMode")}
      title={isDark ? t("common.lightMode") : t("common.darkMode")}
    >
      {isDark ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
      {!compact && <span>{isDark ? t("common.lightMode") : t("common.darkMode")}</span>}
    </button>
  );
}

export function LanguagePicker() {
  const { i18n, t } = useTranslation();
  const readyCodes = new Set(["en", "hi"]);
  const readyLangs = LANGUAGES.filter((l) => readyCodes.has(l.code));
  const fallbackLangs = LANGUAGES.filter((l) => !readyCodes.has(l.code));
  const activeValue = readyCodes.has(i18n.language) ? i18n.language : "en";

  return (
    <label className="dh-lang-picker" aria-label={t("common.language")}>
      <Globe size={16} aria-hidden="true" />
      <select
        value={activeValue}
        onChange={(e) => changeLanguage(e.target.value)}
        aria-label={t("common.language")}
      >
        <optgroup label={t("common.langReady")}>
          {readyLangs.map((lang) => (
            <option key={lang.code} value={lang.code}>
              {lang.native}
            </option>
          ))}
        </optgroup>
        <optgroup label={t("common.langFallback")}>
          {fallbackLangs.map((lang) => (
            <option key={lang.code} value={lang.code} disabled>
              {lang.native} — {t("common.comingSoon")}
            </option>
          ))}
        </optgroup>
      </select>
    </label>
  );
}
