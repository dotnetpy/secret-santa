import { useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../api.ts";
import ErrorText from "./ErrorText.tsx";
import Modal from "./Modal.tsx";

export default function Confirm({
  title,
  body,
  confirmLabel,
  danger = false,
  onConfirm,
  onCancel,
}: {
  title: string;
  body: string;
  confirmLabel: string;
  danger?: boolean;
  onConfirm: () => Promise<void>;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  return (
    <Modal title={title} onClose={onCancel}>
      <p className="opacity-90">{body}</p>
      <ErrorText code={error} />
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>
          {t("common.cancel")}
        </button>
        <button
          type="button"
          disabled={busy}
          className={danger ? "btn-danger" : "btn-primary"}
          onClick={async () => {
            setBusy(true);
            try {
              await onConfirm();
            } catch (e) {
              setError(e instanceof ApiError ? e.code : "unknown");
              setBusy(false);
            }
          }}
        >
          {confirmLabel}
        </button>
      </div>
    </Modal>
  );
}
