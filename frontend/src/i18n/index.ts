import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";
import it from "./locales/it.json";
import pt from "./locales/pt.json";

export const LANGUAGES = ["it", "pt", "en"] as const;
export type Language = (typeof LANGUAGES)[number];

const STORAGE_KEY = "lang";

function savedLanguage(): Language | undefined {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return LANGUAGES.find((l) => l === value);
  } catch {
    return undefined;
  }
}

// Preference order: a flag the user picked, then the person's language (after login), then Italian.
i18n.use(initReactI18next).init({
  resources: { it: { translation: it }, pt: { translation: pt }, en: { translation: en } },
  lng: savedLanguage() ?? "it",
  fallbackLng: "it",
  interpolation: { escapeValue: false },
});

document.documentElement.lang = i18n.language;
i18n.on("languageChanged", (lng) => {
  document.documentElement.lang = lng;
});

/** The user tapped a flag: switch and remember it. */
export function chooseLanguage(lang: Language): void {
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    // Private mode or blocked storage: the choice just won't be remembered.
  }
  void i18n.changeLanguage(lang);
}

/** After login: use the person's language, unless they already picked a flag on this device. */
export function applyAccountLanguage(lang: Language | null): void {
  if (lang && !savedLanguage()) void i18n.changeLanguage(lang);
}

export default i18n;

/** "2026-12-24" -> "24 dic 2026" / "24 de dez. de 2026" / "Dec 24, 2026". Parsed as a local date, not UTC. */
export function formatDate(isoDate: string, lang: string): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  return new Intl.DateTimeFormat(lang, { day: "numeric", month: "short", year: "numeric" }).format(new Date(y, m - 1, d));
}
