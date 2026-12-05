import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

/** Placeholder page for phase 0: proves React and the FastAPI /api live together on Vercel. */
export default function Home() {
  const { t } = useTranslation();
  const [api, setApi] = useState<"checking" | "ok" | "down">("checking");

  useEffect(() => {
    fetch("/api/health")
      .then((r) => setApi(r.ok ? "ok" : "down"))
      .catch(() => setApi("down"));
  }, []);

  return (
    <section className="mt-16 text-center">
      <div className="text-7xl" aria-hidden>
        🎁
      </div>
      <h1 className="mt-6 text-4xl font-bold text-gold">{t("app.title")}</h1>
      <p className="mt-3 text-lg">{t("app.tagline")}</p>
      <p className="mt-10 text-sm opacity-70">{t(`health.${api}`)}</p>
    </section>
  );
}
