import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router";

import { api, ApiError, type DrawSummary } from "../../api.ts";
import DrawForm from "../../components/DrawForm.tsx";
import ErrorText from "../../components/ErrorText.tsx";
import Modal from "../../components/Modal.tsx";
import { formatDate } from "../../i18n/index.ts";

export default function Draws() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const [draws, setDraws] = useState<DrawSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    api
      .draws()
      .then(setDraws)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.code : "unknown"));
  }, []);

  return (
    <section className="pb-16">
      <div className="mb-6 flex items-center justify-between gap-4">
        <h1 className="title text-4xl">{t("draws.title")}</h1>
        <button type="button" className="btn-primary" onClick={() => setAdding(true)}>
          {t("draws.add")}
        </button>
      </div>

      <ErrorText code={error} />
      {draws === null && !error && <p className="opacity-70">{t("common.loading")}</p>}
      {draws?.length === 0 && <p className="card p-6 text-center">{t("draws.empty")}</p>}

      <ul className="space-y-3">
        {draws?.map((d) => (
          <li key={d.id}>
            <Link
              to={`/admin/draws/${d.id}`}
              className="card flex items-center gap-4 p-4 transition hover:brightness-125"
              style={{ borderLeft: `6px solid ${d.color}` }}
            >
              <span className="text-4xl" aria-hidden>
                {d.emoji}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-lg font-semibold">{d.name}</p>
                <p className="text-sm opacity-70">
                  {t("draws.memberCount", { count: d.member_count })}
                  {d.budget && <> · {d.budget}</>}
                  {d.exchange_date && <> · {formatDate(d.exchange_date, i18n.language)}</>}
                </p>
              </div>
              <StatusBadge drawn={d.drawn_at !== null} />
            </Link>
          </li>
        ))}
      </ul>

      {adding && (
        <Modal title={t("draws.addTitle")} onClose={() => setAdding(false)}>
          <DrawForm
            submitLabel={t("draws.create")}
            onCancel={() => setAdding(false)}
            onSubmit={async (input) => {
              const draw = await api.createDraw(input);
              navigate(`/admin/draws/${draw.id}`);
            }}
          />
        </Modal>
      )}
    </section>
  );
}

export function StatusBadge({ drawn }: { drawn: boolean }) {
  const { t } = useTranslation();
  return (
    <span
      className={`shrink-0 rounded-full px-2 py-0.5 text-xs ${
        drawn ? "bg-emerald-500/20 text-emerald-200" : "bg-white/10 opacity-80"
      }`}
    >
      {drawn ? t("draws.statusDrawn") : t("draws.statusDraft")}
    </span>
  );
}
