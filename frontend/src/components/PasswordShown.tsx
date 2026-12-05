import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { PersonWithPassword } from "../api.ts";
import Modal from "./Modal.tsx";

export default function PasswordShown({
  result,
  isNew,
  onClose,
  onSend,
  title,
}: {
  result: PersonWithPassword;
  /** Overrides the default "created" / "new password" title. */
  title?: string;
  isNew: boolean;
  onClose: () => void;
  /** When given, offers to send the login on WhatsApp right away. */
  onSend?: () => void;
}) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);
  const text = `${t("people.usernameLabel")}: ${result.person.username}\n${t("people.passwordLabel")}: ${result.password}`;

  return (
    <Modal
      title={title ?? (isNew ? t("people.createdTitle", { name: result.person.name }) : t("people.resetDone"))}
      onClose={onClose}
    >
      <dl className="space-y-2 rounded-xl bg-black/30 p-4 font-mono text-lg">
        <div className="flex justify-between gap-4">
          <dt className="font-sans text-sm opacity-70">{t("people.usernameLabel")}</dt>
          <dd>{result.person.username}</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="font-sans text-sm opacity-70">{t("people.passwordLabel")}</dt>
          <dd className="text-gold">{result.password}</dd>
        </div>
      </dl>
      {!onSend && <p className="mt-3 text-sm opacity-70">{t("people.passwordHint")}</p>}
      {onSend && (
        <button type="button" className="btn-primary mt-6 w-full bg-[#25d366] text-[#073b2a]" onClick={onSend}>
          {t("send.login")}
        </button>
      )}
      <div className={`flex justify-end gap-2 ${onSend ? "mt-2" : "mt-6"}`}>
        <button
          type="button"
          className="btn-ghost"
          onClick={() => {
            void navigator.clipboard?.writeText(text).then(() => setCopied(true));
          }}
        >
          {copied ? t("common.copied") : t("common.copy")}
        </button>
        <button type="button" className={onSend ? "btn-ghost" : "btn-primary"} onClick={onClose}>
          {t("common.done")}
        </button>
      </div>
    </Modal>
  );
}
