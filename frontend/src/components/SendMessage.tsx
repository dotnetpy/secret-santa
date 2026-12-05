import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError, type Message } from "../api.ts";
import ErrorText from "./ErrorText.tsx";
import Modal from "./Modal.tsx";

/**
 * Preview of a WhatsApp message with three ways out: open WhatsApp with the text
 * prefilled (the admin presses send there), copy it, or just mark it as sent.
 * Opening WhatsApp marks it as sent too, since that's almost always what happens next.
 */
export default function SendMessage({
  title,
  load,
  sent,
  onMark,
  onClose,
}: {
  title: string;
  load: () => Promise<Message>;
  sent: boolean;
  onMark: (sent: boolean) => Promise<void>;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [message, setMessage] = useState<Message | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);

  // Load once per dialog, even if the parent passes a new `load` function on re-render.
  const loadRef = useRef(load);
  useEffect(() => {
    loadRef
      .current()
      .then(setMessage)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.code : "unknown"));
  }, []);

  async function mark(value: boolean) {
    setBusy(true);
    setError(null);
    try {
      await onMark(value);
    } catch (e) {
      setError(e instanceof ApiError ? e.code : "unknown");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal title={title} onClose={onClose}>
      {!message && !error && <p className="opacity-70">{t("common.loading")}</p>}
      {message && (
        <>
          <p className="rounded-xl bg-[#005c4b] p-4 text-sm whitespace-pre-wrap shadow-inner">{message.text}</p>
          {!message.whatsapp_url && <p className="mt-3 text-sm opacity-80">{t("send.noPhone")}</p>}
          <div className="mt-4 flex flex-col gap-2">
            {message.whatsapp_url && (
              <a
                href={message.whatsapp_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary bg-[#25d366] text-center text-[#073b2a]"
                onClick={() => {
                  if (!sent) void mark(true);
                }}
              >
                {t("send.openWhatsApp")}
              </a>
            )}
            <button
              type="button"
              className="btn-ghost"
              onClick={() => {
                void navigator.clipboard?.writeText(message.text).then(() => setCopied(true));
              }}
            >
              {copied ? t("common.copied") : t("send.copy")}
            </button>
          </div>
        </>
      )}
      <ErrorText code={error} className="mt-3" />
      <div className="mt-6 flex items-center justify-between gap-2 border-t border-white/10 pt-4">
        <label className="flex cursor-pointer items-center gap-2 text-sm">
          <input
            type="checkbox"
            className="size-4 accent-gold"
            checked={sent}
            disabled={busy}
            onChange={(e) => void mark(e.target.checked)}
          />
          {t("send.markSent")}
        </label>
        <button type="button" className="btn-primary" onClick={onClose}>
          {t("common.done")}
        </button>
      </div>
    </Modal>
  );
}
