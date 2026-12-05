import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, ApiError, type Person, type PersonWithPassword } from "../../api.ts";
import Confirm from "../../components/Confirm.tsx";
import ErrorText from "../../components/ErrorText.tsx";
import { Flag } from "../../components/LanguagePicker.tsx";
import Modal from "../../components/Modal.tsx";
import PasswordShown from "../../components/PasswordShown.tsx";
import PersonForm from "../../components/PersonForm.tsx";
import SendMessage from "../../components/SendMessage.tsx";

type Dialog =
  | { kind: "add" }
  | { kind: "edit"; person: Person }
  | { kind: "delete"; person: Person }
  | { kind: "reset"; person: Person }
  | { kind: "password"; result: PersonWithPassword; isNew: boolean; title?: string }
  | { kind: "send"; id: string };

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

  async function showCredentials(person: Person) {
    try {
      const { password } = await api.credentials(person.id);
      setDialog({
        kind: "password",
        result: { person, password },
        isNew: false,
        title: t("people.loginOf", { name: person.name }),
      });
    } catch (e) {
      setLoadError(e instanceof ApiError ? e.code : "unknown");
    }
  }

  return (
    <section className="pb-16">
      <div className="mb-6 flex items-center justify-between gap-4">
        <h1 className="title text-4xl">{t("people.title")}</h1>
        <button type="button" className="btn-primary" onClick={() => setDialog({ kind: "add" })}>
          {t("people.add")}
        </button>
      </div>

      <ErrorText code={loadError} />
      {people === null && !loadError && <p className="opacity-70">{t("common.loading")}</p>}
      {people?.length === 0 && <p className="card p-6 text-center">{t("people.empty")}</p>}

      <ul className="space-y-3">
        {people?.map((p) => (
          <li key={p.id} className="card p-4">
            <div className="flex items-start justify-between gap-3">
              <button
                type="button"
                className="group min-w-0 rounded-lg text-left"
                onClick={() => void showCredentials(p)}
                aria-label={t("people.viewLogin", { name: p.name })}
              >
                <p className="flex items-center gap-2 text-lg font-semibold">
                  <Flag lang={p.lang} />
                  <span className="truncate group-hover:underline">{p.name}</span>
                </p>
                <p className="text-sm opacity-70">
                  @{p.username}
                  {p.phone && <> · +{p.phone}</>}
                </p>
                <p className="mt-0.5 text-sm text-gold group-hover:underline">🔑 {t("people.viewLoginShort")}</p>
              </button>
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

            <button
              type="button"
              className={`mt-3 w-full rounded-lg px-3 py-2.5 font-semibold ring-1 transition ${
                p.login_sent_at
                  ? "ring-white/20 hover:bg-white/10"
                  : "bg-[#25d366] text-[#073b2a] ring-[#25d366] hover:brightness-110"
              }`}
              onClick={() => setDialog({ kind: "send", id: p.id })}
            >
              {p.login_sent_at ? t("send.loginAgain") : t("send.login")}
            </button>
            <div className="mt-2 grid grid-cols-3 gap-2 text-sm">
              <button type="button" className="btn-ghost" onClick={() => setDialog({ kind: "edit", person: p })}>
                {t("common.edit")}
              </button>
              <button
                type="button"
                className="btn-ghost"
                aria-label={t("people.newPassword")}
                onClick={() => setDialog({ kind: "reset", person: p })}
              >
                {t("people.newPasswordShort")}
              </button>
              <button type="button" className="btn-ghost text-red-300" onClick={() => setDialog({ kind: "delete", person: p })}>
                {t("common.delete")}
              </button>
            </div>
          </li>
        ))}
      </ul>

      {dialog?.kind === "add" && (
        <Modal title={t("people.addTitle")} onClose={close}>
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

      {dialog?.kind === "password" && (
        <PasswordShown
          {...dialog}
          onClose={close}
          onSend={() => setDialog({ kind: "send", id: dialog.result.person.id })}
        />
      )}

      {dialog?.kind === "send" && (
        <SendMessage
          title={t("send.loginTitle", { name: people?.find((p) => p.id === dialog.id)?.name ?? "" })}
          load={() => api.loginMessage(dialog.id)}
          sent={Boolean(people?.find((p) => p.id === dialog.id)?.login_sent_at)}
          onMark={async (sent) => {
            const updated = await api.setLoginSent(dialog.id, sent);
            setPeople((prev) => prev?.map((p) => (p.id === updated.id ? updated : p)) ?? null);
          }}
          onClose={close}
        />
      )}
    </section>
  );
}
