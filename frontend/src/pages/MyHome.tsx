import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, ApiError, type MyDraw } from "../api.ts";
import { useAuth } from "../auth.tsx";
import ErrorText from "../components/ErrorText.tsx";
import GiftReveal from "../components/GiftReveal.tsx";
import Wishlist from "../components/Wishlist.tsx";
import { formatDate } from "../i18n/index.ts";

/** The person's home: one card per draw they're in. */
export default function MyHome() {
  const { t } = useTranslation();
  const { me } = useAuth();
  const [draws, setDraws] = useState<MyDraw[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const firstName = me?.name.split(" ")[0] ?? "";

  useEffect(() => {
    api
      .myDraws()
      .then(setDraws)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.code : "unknown"));
  }, []);

  const markSeen = (id: string) => setDraws((prev) => prev?.map((d) => (d.id === id ? { ...d, seen: true } : d)) ?? null);

  return (
    <section className="pb-16">
      <h1 className="mt-4 text-center text-3xl font-bold text-gold">{t("my.hello", { name: firstName })}</h1>

      <ErrorText code={error} className="mt-6" />
      {draws === null && !error && <p className="mt-10 text-center opacity-70">{t("common.loading")}</p>}
      {draws?.length === 0 && (
        <div className="mt-10 text-center">
          <div className="text-6xl" aria-hidden>
            🎄
          </div>
          <p className="mt-4 text-lg">{t("my.noDraws")}</p>
        </div>
      )}

      <div className="mt-8 space-y-8">
        {draws?.map((d) => <DrawCard key={d.id} draw={d} onSeen={() => markSeen(d.id)} />)}
      </div>
    </section>
  );
}

function DrawCard({ draw, onSeen }: { draw: MyDraw; onSeen: () => void }) {
  const { t, i18n } = useTranslation();
  const details = [draw.budget && t("my.budget", { budget: draw.budget }), draw.exchange_date && formatDate(draw.exchange_date, i18n.language)]
    .filter(Boolean)
    .join(" · ");

  return (
    <article className="overflow-hidden rounded-2xl bg-white/5 ring-1 ring-white/10" style={{ borderTop: `6px solid ${draw.color}` }}>
      <header className="flex items-center gap-4 p-5">
        <span className="text-5xl" aria-hidden>
          {draw.emoji}
        </span>
        <div className="min-w-0">
          <h2 className="text-2xl font-bold">{draw.name}</h2>
          {details && <p className="text-sm opacity-80">{details}</p>}
        </div>
      </header>

      <div className="border-t border-white/10 p-5">
        {draw.drawn ? (
          <GiftReveal drawId={draw.id} seen={draw.seen} onSeen={onSeen} />
        ) : (
          <div className="py-6 text-center">
            <div className="text-5xl opacity-80" aria-hidden>
              ⏳
            </div>
            <p className="mt-3 text-lg font-semibold">{t("my.waiting")}</p>
            <p className="text-sm opacity-70">{t("my.waitingHint")}</p>
          </div>
        )}
      </div>

      {draw.drawn && (
        <div className="border-t border-white/10 p-5">
          <h3 className="font-semibold">{t("my.matchIdeas")}</h3>
          {draw.match_wishlist ? (
            <p className="mt-2 rounded-lg bg-black/20 p-3 whitespace-pre-wrap">{draw.match_wishlist}</p>
          ) : (
            <p className="mt-1 text-sm opacity-70">{t("my.matchIdeasEmpty")}</p>
          )}
        </div>
      )}

      <div className="border-t border-white/10 p-5">
        <Wishlist drawId={draw.id} initial={draw.my_wishlist} />
      </div>
    </article>
  );
}
