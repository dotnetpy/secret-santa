import { useTranslation } from "react-i18next";

import { chooseLanguage, LANGUAGES, type Language } from "../i18n/index.ts";

/** Flags as inline SVG: Windows shows flag emojis as letters. */
const FLAGS: Record<Language, { label: string; svg: React.ReactNode }> = {
  it: {
    label: "Italiano",
    svg: (
      <svg viewBox="0 0 3 2">
        <rect width="1" height="2" fill="#009246" />
        <rect x="1" width="1" height="2" fill="#fff" />
        <rect x="2" width="1" height="2" fill="#ce2b37" />
      </svg>
    ),
  },
  pt: {
    label: "Português",
    svg: (
      <svg viewBox="0 0 20 14">
        <rect width="20" height="14" fill="#009c3b" />
        <path d="M10 1.5 18.5 7 10 12.5 1.5 7z" fill="#ffdf00" />
        <circle cx="10" cy="7" r="3.2" fill="#002776" />
      </svg>
    ),
  },
  en: {
    label: "English",
    svg: (
      <svg viewBox="0 0 60 30">
        <rect width="60" height="30" fill="#012169" />
        <path d="M0 0 60 30M60 0 0 30" stroke="#fff" strokeWidth="6" />
        <path d="M0 0 60 30M60 0 0 30" stroke="#c8102e" strokeWidth="2" />
        <path d="M30 0v30M0 15h60" stroke="#fff" strokeWidth="10" />
        <path d="M30 0v30M0 15h60" stroke="#c8102e" strokeWidth="6" />
      </svg>
    ),
  },
};

/** A small inline flag, e.g. to show a person's language in a list. */
export function Flag({ lang }: { lang: Language }) {
  return (
    <span role="img" aria-label={FLAGS[lang].label} className="inline-block h-4 w-6 overflow-hidden rounded-[2px] align-middle">
      {FLAGS[lang].svg}
    </span>
  );
}

export default function LanguagePicker() {
  const { i18n } = useTranslation();

  return (
    <nav className="flex gap-2">
      {LANGUAGES.map((lang) => (
        <button
          key={lang}
          type="button"
          aria-label={FLAGS[lang].label}
          aria-pressed={i18n.resolvedLanguage === lang}
          onClick={() => chooseLanguage(lang)}
          className={`h-6 w-9 overflow-hidden rounded-sm ring-2 transition ${
            i18n.resolvedLanguage === lang ? "ring-gold" : "ring-transparent opacity-60 hover:opacity-100"
          }`}
        >
          {FLAGS[lang].svg}
        </button>
      ))}
    </nav>
  );
}
