import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router";

import { api, ApiError, type DrawDetail as Draw, type Member, type Person, type PersonWithPassword } from "../../api.ts";
import Confirm from "../../components/Confirm.tsx";
import DrawForm from "../../components/DrawForm.tsx";
import ErrorText from "../../components/ErrorText.tsx";
import Modal from "../../components/Modal.tsx";
import PasswordShown from "../../components/PasswordShown.tsx";
import PersonForm from "../../components/PersonForm.tsx";
import SendMessage from "../../components/SendMessage.tsx";
import { formatDate } from "../../i18n/index.ts";
import { StatusBadge } from "./Draws.tsx";

const MIN_MEMBERS = 3;

type Dialog =
  | { kind: "edit" }
  | { kind: "delete" }
  | { kind: "run" }
  | { kind: "add" }
  | { kind: "newPerson" }
  | { kind: "password"; result: PersonWithPassword }
  | { kind: "remove"; member: Member }
  | { kind: "notify"; personId: string };

export default function DrawDetail() {
  const { t, i18n } = useTranslation();
  const { drawId = "" } = useParams();
  const navigate = useNavigate();
  const [draw, setDraw] = useState<Draw | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    api
      .draw(drawId)
      .then(setDraw)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.code : "unknown"));
  }, [drawId]);

  useEffect(load, [load]);

  const close = () => setDialog(null);
  /** Apply a draw returned by the API, telling the admin if it was redrawn or went back to draft. */
  const update = (next: Draw) => {
    if (draw?.drawn_at && next.drawn_at && next.drawn_at !== draw.drawn_at) setNotice("draws.redrawn");
    else if (draw?.drawn_at && !next.drawn_at) setNotice("draws.backToDraft");
    else setNotice(null);
    setDraw(next);
  };

  if (error) {
    return (
      <section>
        <BackLink />
        <ErrorText code={error} className="mt-4" />
      </section>
    );
  }
  if (!draw) return <p className="opacity-70">{t("common.loading")}</p>;

  const drawn = draw.drawn_at !== null;
  const canRun = draw.member_count >= MIN_MEMBERS;
  const seenCount = draw.members.filter((m) => m.seen).length;

  return (
    <section className="pb-16">
      <BackLink />

      <header className="card mt-4 p-5" style={{ borderTop: `6px solid ${draw.color}` }}>
        <div className="flex items-start gap-4">
          <span className="text-5xl" aria-hidden>
            {draw.emoji}
          </span>
          <div className="min-w-0 flex-1">
            <h1 className="title text-3xl">{draw.name}</h1>
            <p className="mt-1 text-sm opacity-80">
              {[draw.budget, draw.exchange_date && formatDate(draw.exchange_date, i18n.language)].filter(Boolean).join(" · ") ||
                t("draws.noDetails")}
            </p>
          </div>
          <StatusBadge drawn={drawn} />
        </div>
        <div className="mt-4 flex flex-wrap gap-2 text-sm">
          <button type="button" className="btn-ghost" onClick={() => setDialog({ kind: "edit" })}>
            {t("common.edit")}
          </button>
          <button type="button" className="btn-ghost text-red-300" onClick={() => setDialog({ kind: "delete" })}>
            {t("common.delete")}
          </button>
        </div>
      </header>

      <div className="card mt-6 bg-[#26402a]/95 p-5 text-center ring-gold/30">
        <button
          type="button"
          className="btn-primary w-full text-lg"
          disabled={!canRun}
          onClick={() => setDialog({ kind: "run" })}
        >
          {drawn ? t("draws.redraw") : t("draws.run")}
        </button>
        <p className="mt-2 text-sm opacity-80">
          {!canRun
            ? t("draws.needMore", { count: MIN_MEMBERS - draw.member_count })
            : drawn
              ? t("draws.seenCount", { seen: seenCount, total: draw.member_count })
              : t("draws.readyToRun")}
        </p>
      </div>

      {notice && (
        <p role="status" className="mt-4 rounded-lg bg-emerald-500/15 px-3 py-2 text-sm text-emerald-100">
          {t(notice)}
        </p>
      )}

      <div className="mt-8 mb-3 flex items-center justify-between gap-4">
        <h2 className="text-xl font-semibold">{t("draws.members", { count: draw.member_count })}</h2>
        <button type="button" className="btn-ghost text-sm" onClick={() => setDialog({ kind: "add" })}>
          {t("draws.addMembers")}
        </button>
      </div>

      {draw.members.length === 0 ? (
        <p className="card p-6 text-center">{t("draws.noMembers")}</p>
      ) : (
        <ul className="card divide-y divide-white/10">
          {draw.members.map((m) => (
            <li key={m.person_id} className="flex items-center justify-between gap-3 px-4 py-3">
              <div className="min-w-0">
                <p className="truncate font-semibold">{m.name}</p>
                <p className="text-xs opacity-70">
                  @{m.username}
                  {drawn && (
                    <>
                      {" · "}
                      <span className={m.seen ? "text-emerald-300" : undefined}>
                        {m.seen ? t("draws.seen") : t("draws.notSeen")}
                      </span>
                    </>
                  )}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-1">
                {drawn && (
                  <button
                    type="button"
                    className={`rounded-lg px-2.5 py-1.5 text-sm ring-1 ${
                      m.notified_at ? "opacity-80 ring-white/20 hover:bg-white/10" : "bg-[#25d366]/15 ring-[#25d366]/60"
                    }`}
                    onClick={() => setDialog({ kind: "notify", personId: m.person_id })}
                  >
                    {m.notified_at ? t("send.notified") : t("send.notify")}
                  </button>
                )}
                <button
                  type="button"
                  aria-label={t("draws.removeLabel", { name: m.name })}
                  className="grid size-9 place-items-center rounded-lg text-red-300 hover:bg-white/10"
                  onClick={() => setDialog({ kind: "remove", member: m })}
                >
                  ✕
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {dialog?.kind === "edit" && (
        <Modal title={t("draws.edit")} onClose={close}>
          <DrawForm
            initial={draw}
            submitLabel={t("common.save")}
            onCancel={close}
            onSubmit={async (input) => {
              update(await api.updateDraw(draw.id, input));
              close();
            }}
          />
        </Modal>
      )}

      {dialog?.kind === "delete" && (
        <Confirm
          title={t("draws.deleteTitle", { name: draw.name })}
          body={t("draws.deleteBody")}
          confirmLabel={t("common.delete")}
          danger
          onCancel={close}
          onConfirm={async () => {
            await api.deleteDraw(draw.id);
            navigate("/admin/draws");
          }}
        />
      )}

      {dialog?.kind === "run" && (
        <Confirm
          title={drawn ? t("draws.redrawTitle") : t("draws.runTitle")}
          body={drawn ? t("draws.redrawBody") : t("draws.runBody", { count: draw.member_count })}
          confirmLabel={drawn ? t("draws.redraw") : t("draws.run")}
          onCancel={close}
          onConfirm={async () => {
            const next = await api.runDraw(draw.id);
            setDraw(next);
            setNotice(drawn ? "draws.redrawn" : "draws.drawnNow");
            close();
          }}
        />
      )}

      {dialog?.kind === "remove" && (
        <Confirm
          title={t("draws.removeTitle", { name: dialog.member.name })}
          body={
            !drawn
              ? t("draws.removeBodyDraft")
              : draw.member_count - 1 >= MIN_MEMBERS
                ? t("draws.removeBodyRedraw")
                : t("draws.removeBodyReset")
          }
          confirmLabel={t("draws.remove")}
          danger
          onCancel={close}
          onConfirm={async () => {
            update(await api.removeMember(draw.id, dialog.member.person_id));
            close();
          }}
        />
      )}

      {dialog?.kind === "add" && (
        <AddMembers
          draw={draw}
          onCancel={close}
          onNewPerson={() => setDialog({ kind: "newPerson" })}
          onAdded={(next) => {
            update(next);
            close();
          }}
        />
      )}

      {dialog?.kind === "newPerson" && (
        <Modal title={t("people.addTitle")} onClose={close}>
          <PersonForm
            submitLabel={t("draws.createAndAdd")}
            onCancel={close}
            onSubmit={async (input) => {
              const result = await api.createPerson(input);
              update(await api.addMembers(draw.id, [result.person.id]));
              setDialog({ kind: "password", result });
            }}
          />
        </Modal>
      )}

      {dialog?.kind === "password" && <PasswordShown result={dialog.result} isNew onClose={close} />}

      {dialog?.kind === "notify" && (
        <SendMessage
          title={t("send.notifyTitle", { name: draw.members.find((m) => m.person_id === dialog.personId)?.name ?? "" })}
          load={async () => {
            const all = await api.drawMessages(draw.id);
            const mine = all.find((m) => m.person_id === dialog.personId);
            if (!mine) throw new ApiError(404, "not_a_member");
            return mine;
          }}
          sent={Boolean(draw.members.find((m) => m.person_id === dialog.personId)?.notified_at)}
          onMark={async (sent) => setDraw(await api.setNotified(draw.id, dialog.personId, sent))}
          onClose={close}
        />
      )}
    </section>
  );
}

function BackLink() {
  const { t } = useTranslation();
  return (
    <Link to="/admin/draws" className="text-sm opacity-80 hover:opacity-100">
      ← {t("draws.title")}
    </Link>
  );
}

/** Searchable checklist of people not yet in the draw, plus a shortcut to register someone new. */
function AddMembers({
  draw,
  onAdded,
  onNewPerson,
  onCancel,
}: {
  draw: Draw;
  onAdded: (draw: Draw) => void;
  onNewPerson: () => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [people, setPeople] = useState<Person[] | null>(null);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .people()
      .then(setPeople)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.code : "unknown"));
  }, []);

  const candidates = useMemo(() => {
    const inDraw = new Set(draw.members.map((m) => m.person_id));
    const q = normalize(query);
    return (people ?? []).filter(
      (p) => !inDraw.has(p.id) && (!q || normalize(p.name).includes(q) || p.username.includes(q)),
    );
  }, [people, draw.members, query]);

  const toggle = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  async function add() {
    setBusy(true);
    setError(null);
    try {
      onAdded(await api.addMembers(draw.id, [...selected]));
    } catch (e) {
      setError(e instanceof ApiError ? e.code : "unknown");
      setBusy(false);
    }
  }

  return (
    <Modal title={t("draws.addMembers")} onClose={onCancel}>
      <input
        className="field"
        type="search"
        placeholder={t("draws.search")}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        autoFocus
      />
      <ul className="mt-3 max-h-72 overflow-y-auto rounded-lg bg-black/20">
        {people === null && !error && <li className="p-3 text-sm opacity-70">{t("common.loading")}</li>}
        {people !== null && candidates.length === 0 && (
          <li className="p-3 text-sm opacity-70">{query ? t("draws.noMatches") : t("draws.everyoneIn")}</li>
        )}
        {candidates.map((p) => (
          <li key={p.id}>
            <label className="flex cursor-pointer items-center gap-3 px-3 py-2 hover:bg-white/5">
              <input
                type="checkbox"
                className="size-4 accent-gold"
                checked={selected.has(p.id)}
                onChange={() => toggle(p.id)}
              />
              <span className="flex-1">{p.name}</span>
              <span className="text-xs opacity-60">@{p.username}</span>
            </label>
          </li>
        ))}
      </ul>
      <button type="button" className="mt-3 text-sm text-gold hover:underline" onClick={onNewPerson}>
        {t("draws.newPerson")}
      </button>
      {draw.drawn_at && selected.size > 0 && <p className="mt-3 text-sm opacity-80">{t("draws.addWillRedraw")}</p>}
      <ErrorText code={error} className="mt-3" />
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>
          {t("common.cancel")}
        </button>
        <button type="button" className="btn-primary" disabled={busy || selected.size === 0} onClick={add}>
          {t("draws.addSelected", { count: selected.size })}
        </button>
      </div>
    </Modal>
  );
}

/** Lowercase without accents, so "lucia" finds "Lúcia". */
function normalize(text: string): string {
  return text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().trim();
}
