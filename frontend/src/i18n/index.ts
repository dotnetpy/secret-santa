import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";
import it from "./locales/it.json";
import pt from "./locales/pt.json";

export const LANGUAGES = ["it", "pt", "en"] as const;
export type Language = (typeof LANGUAGES)[number];

const STORAGE_KEY = "lang";

function savedLanguage(): Language | undefined {
  const value = localStorage.getItem(STORAGE_KEY);
  return LANGUAGES.find((l) => l === value);
}

// Preference order: saved choice, then the participant's language (set after login), then Italian.
i18n.use(initReactI18next).init({
  resources: { it: { translation: it }, pt: { translation: pt }, en: { translation: en } },
  lng: savedLanguage() ?? "it",
  fallbackLng: "it",
  interpolation: { escapeValue: false },
});

i18n.on("languageChanged", (lng) => {
  localStorage.setItem(STORAGE_KEY, lng);
  document.documentElement.lang = lng;
});

export default i18n;
