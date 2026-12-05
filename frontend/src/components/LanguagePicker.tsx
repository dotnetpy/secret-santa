import { useTranslation } from "react-i18next";

import { chooseLanguage, LANGUAGES, type Language } from "../i18n/index.ts";

/** The 50 stars of the US flag, simplified to dots: 9 rows alternating 6 and 5. */
const US_STARS: [number, number][] = Array.from({ length: 9 }, (_, row) =>
  Array.from({ length: row % 2 === 0 ? 6 : 5 }, (_, col): [number, number] => [
    41 + (row % 2) * 41 + col * 82,
    35 + row * 35,
  ]),
).flat();

/** Flags as inline SVG: Windows shows flag emojis as letters. English uses the US flag. */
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
      <svg viewBox="0 0 1235 650">
        <rect width="1235" height="650" fill="#b22234" />
        {[1, 3, 5, 7, 9, 11].map((i) => (
          <rect key={i} y={i * 50} width="1235" height="50" fill="#fff" />
        ))}
        <rect width="494" height="350" fill="#3c3b6e" />
        {US_STARS.map(([cx, cy]) => (
          <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r="12" fill="#fff" />
        ))}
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
