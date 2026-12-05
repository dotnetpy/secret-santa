import { useState } from "react";
import { useTranslation } from "react-i18next";

import { api, ApiError } from "../api.ts";
import ErrorText from "./ErrorText.tsx";

const MAX_LENGTH = 500;

/** My gift ideas for one draw. Whoever drew me reads them. */
export default function Wishlist({ drawId, initial }: { drawId: string; initial: string }) {
  const { t } = useTranslation();
  const [saved, setSaved] = useState(initial);
  const [text, setText] = useState(initial);
  const [status, setStatus] = useState<"idle" | "saving" | "saved">("idle");
  const [error, setError] = useState<string | null>(null);
  const dirty = text.trim() !== saved;

  async function save() {
    setStatus("saving");
    setError(null);
    try {
      await api.saveWishlist(drawId, text);
      setSaved(text.trim());
      setText(text.trim());
      setStatus("saved");
    } catch (e) {
      setError(e instanceof ApiError ? e.code : "unknown");
      setStatus("idle");
    }
  }

  const id = `wishlist-${drawId}`;
  return (
    <div>
      <label htmlFor={id} className="font-semibold">
        {t("my.myIdeas")}
      </label>
      <p className="text-sm opacity-70">{t("my.myIdeasHint")}</p>
      <textarea
        id={id}
        className="field min-h-28 resize-y"
        value={text}
        maxLength={MAX_LENGTH}
        placeholder={t("my.myIdeasPlaceholder")}
        onChange={(e) => {
          setText(e.target.value);
          setStatus("idle");
        }}
      />
      <div className="mt-2 flex items-center justify-between gap-3">
        <span className="text-xs tabular-nums opacity-60">
          {text.length}/{MAX_LENGTH}
        </span>
        <div className="flex items-center gap-3">
          {status === "saved" && !dirty && (
            <span role="status" className="text-sm text-emerald-300">
              {t("my.saved")}
            </span>
          )}
          <button type="button" className="btn-ghost text-sm" disabled={!dirty || status === "saving"} onClick={save}>
            {status === "saving" ? t("my.saving") : t("common.save")}
          </button>
        </div>
      </div>
      <ErrorText code={error} className="mt-2" />
    </div>
  );
}
