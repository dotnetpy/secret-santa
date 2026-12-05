import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../api.ts";
import { useAuth } from "../auth.tsx";

export default function Login() {
  const { t } = useTranslation();
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(username, password);
    } catch (err) {
      setError(err instanceof ApiError ? err.code : "unknown");
      setBusy(false);
    }
  }

  return (
    <section className="mt-10 text-center">
      <div className="text-7xl" aria-hidden>
        🎁
      </div>
      <h1 className="mt-4 text-4xl font-bold text-gold">{t("app.title")}</h1>
      <p className="mt-2 text-lg">{t("app.tagline")}</p>

      <form onSubmit={submit} className="mt-10 space-y-4 text-left">
        <label className="block">
          <span className="text-sm opacity-80">{t("login.username")}</span>
          <input
            className="field"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            autoCorrect="off"
            spellCheck={false}
            required
          />
        </label>
        <label className="block">
          <span className="text-sm opacity-80">{t("login.password")}</span>
          <input
            className="field"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            autoCapitalize="none"
            required
          />
        </label>
        {error && (
          <p role="alert" className="rounded-lg bg-gift/20 px-3 py-2 text-sm">
            {t(`errors.${error}`, { defaultValue: t("errors.unknown") })}
          </p>
        )}
        <button type="submit" disabled={busy} className="btn-primary w-full">
          {t("login.submit")}
        </button>
      </form>
    </section>
  );
}
