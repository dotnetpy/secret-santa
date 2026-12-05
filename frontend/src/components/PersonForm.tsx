import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { ApiError, type Lang, type Person, type PersonInput } from "../api.ts";
import { LANGUAGES } from "../i18n/index.ts";
import ErrorText from "./ErrorText.tsx";
import { Flag } from "./LanguagePicker.tsx";

export default function PersonForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial?: Person;
  submitLabel: string;
  onSubmit: (input: PersonInput) => Promise<void>;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState(initial?.name ?? "");
  const [phone, setPhone] = useState(initial?.phone ? `+${initial.phone}` : "");
  const [lang, setLang] = useState<Lang>(initial?.lang ?? "it");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit({ name, phone, lang });
    } catch (err) {
      setError(err instanceof ApiError ? err.code : "unknown");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block">
        <span className="text-sm opacity-80">{t("people.name")}</span>
        <input className="field" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} required autoFocus />
      </label>
      <label className="block">
        <span className="text-sm opacity-80">{t("people.phone")}</span>
        <input
          className="field"
          type="tel"
          inputMode="tel"
          placeholder="+39 333 123 4567"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
        />
        <span className="mt-1 block text-xs opacity-60">{t("people.phoneHint")}</span>
      </label>
      <fieldset>
        <legend className="text-sm opacity-80">{t("people.language")}</legend>
        <div className="mt-1 flex gap-2">
          {LANGUAGES.map((l) => (
            <label
              key={l}
              className={`flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 ring-1 ${
                lang === l ? "bg-gold/15 ring-gold" : "ring-white/20"
              }`}
            >
              <input type="radio" name="lang" value={l} checked={lang === l} onChange={() => setLang(l)} className="sr-only" />
              <Flag lang={l} />
              <span className="text-sm">{t(`languages.${l}`)}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <ErrorText code={error} />
      <div className="flex justify-end gap-2 pt-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>
          {t("common.cancel")}
        </button>
        <button type="submit" className="btn-primary" disabled={busy}>
          {submitLabel}
        </button>
      </div>
    </form>
  );
}
