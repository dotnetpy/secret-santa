import { useTranslation } from "react-i18next";

import { useAuth } from "../auth.tsx";

/** The person's home. The per-draw cards (gift reveal, wishlists) arrive in phase 3. */
export default function MyHome() {
  const { t } = useTranslation();
  const { me } = useAuth();
  const firstName = me?.name.split(" ")[0] ?? "";

  return (
    <section className="mt-10 text-center">
      <div className="text-7xl" aria-hidden>
        🎄
      </div>
      <h1 className="mt-4 text-3xl font-bold text-gold">{t("my.hello", { name: firstName })}</h1>
      <p className="mt-4 text-lg">{t("my.waiting")}</p>
    </section>
  );
}
