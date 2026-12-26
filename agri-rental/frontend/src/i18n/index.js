import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";
import { RTL_CODES, loadScriptFont } from "./languages";

const LANG_KEY = "dharti_lang";
const loaders = {
  hi: () => import("./locales/hi.json"),
};

function applyLangMeta(code) {
  if (typeof document === "undefined") return;
  document.documentElement.lang = code;
  document.documentElement.dir = RTL_CODES.has(code) ? "rtl" : "ltr";
  loadScriptFont(code);
}

const initialLang =
  typeof window !== "undefined" ? window.localStorage.getItem(LANG_KEY) || "en" : "en";

i18n.use(initReactI18next).init({
  resources: { en: { translation: en } },
  lng: "en",
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

export async function changeLanguage(code) {
  if (!i18n.hasResourceBundle(code, "translation") && loaders[code]) {
    const mod = await loaders[code]();
    i18n.addResourceBundle(code, "translation", mod.default || mod, true, true);
  }
  await i18n.changeLanguage(code);
  if (typeof window !== "undefined") {
    window.localStorage.setItem(LANG_KEY, code);
  }
  applyLangMeta(code);
}

// Initialize persisted non-English language lazily
if (initialLang && initialLang !== "en") {
  changeLanguage(initialLang).catch(() => applyLangMeta("en"));
} else {
  applyLangMeta("en");
}

export default i18n;
