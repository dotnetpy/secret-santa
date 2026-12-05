import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { api, ApiError, type Lang, type Person, type PersonInput, type PersonWithPassword } from "../../api.ts";
import { Flag } from "../../components/LanguagePicker.tsx";
import Modal from "../../components/Modal.tsx";
import { LANGUAGES } from "../../i18n/index.ts";

type Dialog =
  | { kind: "add" }
  | { kind: "edit"; person: Person }
  | { kind: "delete"; person: Person }
  | { kind: "reset"; person: Person }
  | { kind: "password"; result: PersonWithPassword; isNew: boolean };

export default function People() {
  const { t } = useTranslation();
  const [people, setPeople] = useState<Person[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [dialog, setDialog] = useState<Dialog | null>(null);

  async function reload() {
    try {
      setPeople(await api.people());
      setLoadError(null);
    } catch (e) {
      setLoadError(e instanceof ApiError ? e.code : "unknown");
    }
  }

  useEffect(() => {
    void reload();
  }, []);

  const close = () => setDialog(null);

  return (
    <section className="pb-16">
      <div className="mb-6 flex items-center justify-between gap-4">
        <h1 className="text-3xl font-bold text-gold">{t("people.title")}</h1>
        <button type="button" className="btn-primary" onClick={() => setDialog({ kind: "add" })}>
          {t("people.add")}
        </button>
      </div>

      {loadError && <p role="alert">{t(`errors.${loadError}`, { defaultValue: t("errors.unknown") })}</p>}
      {people === null && !loadError && <p className="opacity-70">{t("common.loading")}</p>}
      {people?.length === 0 && <p className="rounded-xl bg-white/5 p-6 text-center opacity-80">{t("people.empty")}</p>}

      <ul className="space-y-3">
        {people?.map((p) => (
          <li key={p.id} className="rounded-xl bg-white/5 p-4 ring-1 ring-white/10">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="flex items-center gap-2 text-lg font-semibold">
                  <Flag lang={p.lang} />
                  <span className="truncate">{p.name}</span>
                </p>
                <p className="text-sm opacity-70">
                  @{p.username}
                  {p.phone && <> · +{p.phone}</>}
                </p>
              </div>
              <span
                className={`shrink-0 rounded-full px-2 py-0.5 text-xs ${
                  p.login_sent_at ? "bg-emerald-500/20 text-emerald-200" : "bg-white/10 opacity-80"
                }`}
              >
                {p.login_sent_at ? t("people.loginSent") : t("people.loginNotSent")}
              </span>
            </div>

            {p.draws.length > 0 && (
              <ul className="mt-2 flex flex-wrap gap-1.5">
                {p.draws.map((d) => (
                  <li key={d.id} className="rounded-full bg-gold/15 px-2 py-0.5 text-xs text-gold">
                    {d.emoji} {d.name}
                  </li>
                ))}
              </ul>
            )}

            <div className="mt-3 flex flex-wrap gap-2 text-sm">
              <button type="button" className="btn-ghost" onClick={() => setDialog({ kind: "edit", person: p })}>
                {t("common.edit")}
              </button>
              <button type="button" className="btn-ghost" onClick={() => setDialog({ kind: "reset", person: p })}>
                {t("people.newPassword")}
              </button>
              <button type="button" className="btn-ghost text-red-300" onClick={() => setDialog({ kind: "delete", person: p })}>
                {t("common.delete")}
              </button>
            </div>
          </li>
        ))}
      </ul>

      {dialog?.kind === "add" && (
        <Modal title={t("people.add")} onClose={close}>
          <PersonForm
            submitLabel={t("people.create")}
            onCancel={close}
            onSubmit={async (input) => {
              const result = await api.createPerson(input);
              await reload();
              setDialog({ kind: "password", result, isNew: true });
            }}
          />
        </Modal>
      )}

      {dialog?.kind === "edit" && (
        <Modal title={t("people.edit")} onClose={close}>
          <PersonForm
            initial={dialog.person}
            submitLabel={t("common.save")}
            onCancel={close}
            onSubmit={async (input) => {
              await api.updatePerson(dialog.person.id, input);
              await reload();
              close();
            }}
          />
        </Modal>
      )}

      {dialog?.kind === "delete" && (
        <Confirm
          title={t("people.deleteTitle", { name: dialog.person.name })}
          body={dialog.person.draws.length > 0 ? t("people.deleteInDraws") : t("people.deleteBody")}
          confirmLabel={t("common.delete")}
          danger
          onCancel={close}
          onConfirm={async () => {
            await api.deletePerson(dialog.person.id);
            await reload();
            close();
          }}
        />
      )}

      {dialog?.kind === "reset" && (
        <Confirm
          title={t("people.resetTitle", { name: dialog.person.name })}
          body={t("people.resetBody")}
          confirmLabel={t("people.newPassword")}
          onCancel={close}
          onConfirm={async () => {
            const result = await api.resetPassword(dialog.person.id);
            await reload();
            setDialog({ kind: "password", result, isNew: false });
          }}
        />
      )}

      {dialog?.kind === "password" && <PasswordShown {...dialog} onClose={close} />}
    </section>
  );
}

function PersonForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial?: Person;
  submitLabel: string;
  onSubmit: (input: PersonInput) => Promise<void>;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState(initial?.name ?? "");
  const [phone, setPhone] = useState(initial?.phone ? `+${initial.phone}` : "");
  const [lang, setLang] = useState<Lang>(initial?.lang ?? "it");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit({ name, phone, lang });
    } catch (err) {
      setError(err instanceof ApiError ? err.code : "unknown");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block">
        <span className="text-sm opacity-80">{t("people.name")}</span>
        <input className="field" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} required autoFocus />
      </label>
      <label className="block">
        <span className="text-sm opacity-80">{t("people.phone")}</span>
        <input
          className="field"
          type="tel"
          inputMode="tel"
          placeholder="+39 333 123 4567"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
        />
        <span className="mt-1 block text-xs opacity-60">{t("people.phoneHint")}</span>
      </label>
      <fieldset>
        <legend className="text-sm opacity-80">{t("people.language")}</legend>
        <div className="mt-1 flex gap-2">
          {LANGUAGES.map((l) => (
            <label
              key={l}
              className={`flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 ring-1 ${
                lang === l ? "bg-gold/15 ring-gold" : "ring-white/20"
              }`}
            >
              <input type="radio" name="lang" value={l} checked={lang === l} onChange={() => setLang(l)} className="sr-only" />
              <Flag lang={l} />
              <span className="text-sm">{t(`languages.${l}`)}</span>
            </label>
          ))}
        </div>
      </fieldset>
      {error && (
        <p role="alert" className="rounded-lg bg-gift/20 px-3 py-2 text-sm">
          {t(`errors.${error}`, { defaultValue: t("errors.unknown") })}
        </p>
      )}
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

function Confirm({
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
      {error && (
        <p role="alert" className="mt-3 rounded-lg bg-gift/20 px-3 py-2 text-sm">
          {t(`errors.${error}`, { defaultValue: t("errors.unknown") })}
        </p>
      )}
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

function PasswordShown({ result, isNew, onClose }: { result: PersonWithPassword; isNew: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);
  const text = `${t("people.usernameLabel")}: ${result.person.username}\n${t("people.passwordLabel")}: ${result.password}`;

  return (
    <Modal title={isNew ? t("people.createdTitle", { name: result.person.name }) : t("people.resetDone")} onClose={onClose}>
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
      <p className="mt-3 text-sm opacity-70">{t("people.passwordHint")}</p>
      <div className="mt-6 flex justify-end gap-2">
        <button
          type="button"
          className="btn-ghost"
          onClick={() => {
            void navigator.clipboard?.writeText(text).then(() => setCopied(true));
          }}
        >
          {copied ? t("common.copied") : t("common.copy")}
        </button>
        <button type="button" className="btn-primary" onClick={onClose}>
          {t("common.done")}
        </button>
      </div>
    </Modal>
  );
}
