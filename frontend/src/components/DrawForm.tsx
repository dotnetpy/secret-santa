import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { ApiError, type DrawInput, type DrawSummary } from "../api.ts";
import ErrorText from "./ErrorText.tsx";

const EMOJIS = ["🎁", "🎄", "🎅", "🏠", "💼", "👨‍👩‍👧‍👦", "🎓", "⚽", "🍕", "⭐", "❄️", "🦌"];
const COLORS = ["#c0392b", "#e8b84a", "#1a7f37", "#2563eb", "#7c3aed", "#db2777"];

export default function DrawForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial?: DrawSummary;
  submitLabel: string;
  onSubmit: (input: DrawInput) => Promise<void>;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState(initial?.name ?? "");
  const [emoji, setEmoji] = useState(initial?.emoji ?? EMOJIS[0]);
  const [color, setColor] = useState(initial?.color ?? COLORS[0]);
  const [budget, setBudget] = useState(initial?.budget ?? "");
  const [date, setDate] = useState(initial?.exchange_date ?? "");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit({ name, emoji, color, budget: budget.trim() || null, exchange_date: date || null });
    } catch (err) {
      setError(err instanceof ApiError ? err.code : "unknown");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block">
        <span className="text-sm opacity-80">{t("draws.name")}</span>
        <input
          className="field"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder={t("draws.namePlaceholder")}
          maxLength={80}
          required
          autoFocus
        />
      </label>

      <fieldset>
        <legend className="text-sm opacity-80">{t("draws.emoji")}</legend>
        <div className="mt-1 flex flex-wrap gap-1.5">
          {EMOJIS.map((e) => (
            <button
              key={e}
              type="button"
              aria-pressed={emoji === e}
              onClick={() => setEmoji(e)}
              className={`grid size-10 place-items-center rounded-lg text-xl ring-1 ${
                emoji === e ? "bg-gold/20 ring-gold" : "ring-white/15 hover:bg-white/10"
              }`}
            >
              {e}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend className="text-sm opacity-80">{t("draws.color")}</legend>
        <div className="mt-1 flex gap-2">
          {COLORS.map((c) => (
            <button
              key={c}
              type="button"
              aria-label={c}
              aria-pressed={color === c}
              onClick={() => setColor(c)}
              style={{ backgroundColor: c }}
              className={`size-8 rounded-full ring-offset-2 ring-offset-pine-dark ${color === c ? "ring-2 ring-cream" : ""}`}
            />
          ))}
        </div>
      </fieldset>

      <div className="grid grid-cols-2 items-end gap-3">
        <label className="block">
          <span className="text-sm opacity-80">{t("draws.budget")}</span>
          <input
            className="field"
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
            placeholder="€30"
            maxLength={40}
          />
        </label>
        <label className="block">
          <span className="text-sm opacity-80">{t("draws.date")}</span>
          <input className="field [color-scheme:dark]" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </label>
      </div>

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
