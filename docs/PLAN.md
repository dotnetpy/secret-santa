# Amico Segreto — Application plan

> Source of truth for what we are building. Updated 2026-12-05 to support **multiple named draws**.
> Code, docs and identifiers are in English; the product's UI defaults to Italian (with Portuguese and English).

## 1. Overview

Amico Segreto is a small, festive Secret Santa site. The admin registers people once, creates one or more named
draws ("Amici del Lavoro", "Famiglia Souza"), adds people to each draw, runs each draw, and sends logins over WhatsApp.
Each person logs in once and sees **one card per draw** they belong to. On each card they can unwrap a gift to see who
they're buying for in that draw (for 30 seconds), read that person's gift ideas, and write their own gift ideas for
that draw.

Backend: Python + FastAPI on Vercel. Frontend: React on Vercel's CDN. Database: Neon Postgres (free tier).

### Decisions

| Topic      | Decision                                                                                       |
| ---------- | ---------------------------------------------------------------------------------------------- |
| Backend    | Python 3.14 + FastAPI + Pydantic, deployed as a Vercel Python function                         |
| Frontend   | React + Vite + TypeScript + Tailwind, static on Vercel                                         |
| Database   | Neon Postgres (free, `fra1` Frankfurt), pooled connection; Vercel functions also in `fra1`     |
| Tooling    | uv, ruff, pytest, type hints everywhere                                                        |
| Repo       | `secret-santa` on GitHub (public); every push to `main` deploys                                |
| Languages  | Italian (default), Portuguese, English; flag picker on every screen                            |
| People     | Registered once, independent of draws; one login per person                                    |
| Draws      | Many named draws; each has its own members, pairs, wishlists, and is run/re-run independently  |
| Passwords  | Generated: 12 letters = up to 4 letters of the name + two Italian Christmas words; admin resets |
| Lockout    | 15 minutes after 5 consecutive failed logins for the same username                             |
| Sending    | Prefilled WhatsApp click-to-chat links, one per person, in their language; admin presses send                 |
| Privacy    | The admin never sees who drew whom                                                             |

### Assumptions

- A single admin, configured via environment variables (`ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH`). If the admin also
  plays, they get a regular person account.
- A draw needs 3 to 50 members.
- No e-mail, no open sign-up: only people the admin registered can log in.
- Re-running a draw keeps logins and wishlists; only the pairs change.
- Wishlists are **per draw** (gifts for coworkers differ from gifts for family).

## 2. Screens and flows

Every screen has the flag picker (🇮🇹 🇧🇷 🇺🇸) at the top and falling snow in the background. Mobile first: almost
everyone opens the site from a WhatsApp link.

| Screen        | Who         | Contents                                                                                                                                                                                         |
| ------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Login         | Everyone    | Username, password (with an eye button to show it), "Entra" button. Spotify's compact player (no video) floats in the bottom-right corner on every screen (mounted once in the app shell, so the song keeps playing after login and while navigating) with Mariah Carey's "All I Want for Christmas Is You" (full song for people logged in to Spotify, 30 s preview otherwise). It tries to play on load; browsers block sound until the first interaction, so it then starts on the first tap/click/key press (e.g. tapping the username field). Controlled through Spotify's iFrame API. (YouTube was ruled out: its terms forbid hiding the video.) The server decides whether it's the admin or a person.                                                                                                       |
| People        | Admin       | "Persone": list with name, username, phone, language, "login sent" and the draws they're in. Add / edit / delete / regenerate password. "Send login on WhatsApp" per person.                       |
| Draws         | Admin       | "Sorteggi": list of draws by name with emoji/color, member count and status (draft / drawn). "New draw" button.                                                                                    |
| Draw detail   | Admin       | Name, emoji, color, optional budget and exchange date. Members list with a searchable person picker and a "+ Nuova persona" shortcut. "Run draw" / "Redraw" (with confirmation). Per-member "seen" status and "Send notice on WhatsApp". Never shows pairs. |
| My draws      | Person      | One card per draw: emoji + name, budget, exchange date. Drawn: a closed gift ("Vedi il tuo amico segreto"). Not drawn yet: "In attesa del sorteggio".                                              |
| Draw card     | Person      | Tap the gift: it opens and shows an image with **draw name → match name** for 30 s with a countdown ring, then closes. Below: the match's gift ideas for this draw, and my own gift ideas for this draw (≤ 500 chars, "whoever drew you will read this"). |

### Admin flow

1. Log in with the admin account.
2. In **Persone**, register people (name, phone with country code, language). Username and password are generated.
3. Send each person their login on WhatsApp (one tap per card).
4. In **Sorteggi**, create a draw (name, emoji, color, optional budget/date) and add members with the picker.
5. Press "Run draw" (disabled until 3 members). Then send each member the "new draw" notice.
6. If someone joins or leaves a drawn draw, the admin confirms and the draw is re-run right away; logins don't change.

### Person flow

1. Gets the WhatsApp message with the link, username and password.
2. Logs in (picking a flag if they want). The session lasts 30 days.
3. Sees one card per draw, e.g. Débora sees "💼 Amici del Lavoro" and "🏠 Famiglia Souza".
4. On each card, unwraps the gift to see that draw's match, reads their gift ideas, and writes their own for that draw.

## 3. Data model

Three tables. The admin is not in the database.

### `person`

| Column          | Type                 | Notes                                                          |
| --------------- | -------------------- | -------------------------------------------------------------- |
| id              | uuid, PK             |                                                                |
| name            | text                 | As typed ("Luca Rossi")                                        |
| username        | text, unique         | Lowercase, no accents ("luca", "luca2")                        |
| password_hash   | text                 | bcrypt                                                         |
| password_enc    | text                 | Same password, Fernet-encrypted with `PASSWORD_KEY`, for resending |
| phone           | text, nullable       | Digits only with country code ("393331234567")                 |
| lang            | text                 | `it` / `pt` / `en`, default `it`                               |
| login_sent_at   | timestamptz, null    | When the admin sent the login message                          |
| token_version   | int                  | Bumped on password reset, invalidating old sessions            |
| failed_logins   | int                  | Lockout counter                                                |
| locked_until    | timestamptz, null    | Lockout end                                                    |
| created_at      | timestamptz          |                                                                |

### `draw`

| Column        | Type               | Notes                                               |
| ------------- | ------------------ | --------------------------------------------------- |
| id            | uuid, PK           |                                                     |
| name          | text, unique       | "Famiglia Souza"                                    |
| emoji         | text               | Card icon, default 🎁                               |
| color         | text               | Card accent, hex                                    |
| budget        | text, nullable     | Free text: "€30", "R$ 100"                          |
| exchange_date | date, nullable     |                                                     |
| drawn_at      | timestamptz, null  | Null = draft. Set on every run/re-run               |
| created_at    | timestamptz        |                                                     |

### `membership` (person ↔ draw, plus the pair)

| Column              | Type                | Notes                                                   |
| ------------------- | ------------------- | ------------------------------------------------------- |
| draw_id             | uuid, PK, FK draw   | cascade delete                                          |
| person_id           | uuid, PK, FK person | cascade delete                                          |
| receiver_id         | uuid, nullable      | Who this person gives to in this draw. Null in draft    |
| wishlist            | varchar(500)        | This person's gift ideas for this draw                  |
| wishlist_updated_at | timestamptz, null   |                                                         |
| revealed_at         | timestamptz, null   | First unwrap; the admin sees only "seen"                |
| notified_at         | timestamptz, null   | When the "new draw" notice was sent                     |
| created_at          | timestamptz         |                                                         |

Constraints:

- `(draw_id, receiver_id)` → `membership(draw_id, person_id)`: the receiver must be a member of the same draw.
- Unique `(draw_id, receiver_id)`: nobody receives twice in a draw (NULLs allowed while in draft).
- Check `receiver_id IS NULL OR receiver_id <> person_id`: nobody draws themselves.

Important consequences for services:

- **Re-running a draw** clears all `receiver_id`s of that draw and flushes before assigning new ones
  (`services.draw.run_draw`), so the unique constraint never trips mid-update.
- **Removing a member or deleting a person** that belongs to a drawn draw: first clear the receivers of every affected
  draw (the composite FK has no cascade), delete, then re-run each affected draw that still has ≥ 3 members, or reset
  it to draft (`drawn_at = NULL`) if it now has fewer.
- Every run/re-run resets `revealed_at` ("seen") for the whole draw: everyone has a new match to discover.
  Wishlists and `notified_at` are kept.
- Draw names are unique ignoring case (`draw_name_taken`). Adding someone already in a draw is a no-op.
- Draw error codes: `draw_not_found` (404), `not_a_member` (404), `draw_too_small` / `draw_too_big` /
  `draw_name_taken` (409).
- Why store an encrypted copy of the password: the admin must be able to resend the login message, and the password
  is system-generated. The key lives only in Vercel.

## 4. API

All under `/api`, JSON in/out (except the image). Admin routes require an admin session; `my` routes require a
person session. Errors are returned as codes (`wrong_credentials`, `locked`, `draw_too_small`, …) that the frontend
translates. FastAPI docs at `/api/docs`, disabled in production.

| Method & path                                         | Who    | Does                                                                     |
| ----------------------------------------------------- | ------ | ------------------------------------------------------------------------ |
| `POST /api/auth/login`                                | Public | Checks credentials and lockout, sets the session cookie, returns role    |
| `POST /api/auth/logout`                               | Any    | Clears the cookie                                                        |
| `GET /api/me`                                         | Any    | Role, name, language                                                     |
| `GET /api/admin/people`                               | Admin  | People with draws they're in and "login sent"; no passwords, no pairs    |
| `POST /api/admin/people`                              | Admin  | Create person; generates username and password (returned once, in clear) |
| `PATCH /api/admin/people/{id}`                        | Admin  | Edit name, phone, language                                               |
| `DELETE /api/admin/people/{id}`                       | Admin  | Delete; re-runs or resets affected draws (see §3)                        |
| `POST /api/admin/people/{id}/password`                | Admin  | Regenerate password (returned once), bump `token_version`, clear `login_sent_at` |
| `GET /api/admin/people/{id}/credentials`              | Admin  | Username + current password (tap a person's name in **Persone**)         |
| `GET /api/admin/people/{id}/login-message`            | Admin  | Login message text + WhatsApp link in the person's language               |
| `POST /api/admin/people/{id}/login-sent`              | Admin  | Mark login as sent                                                       |
| `GET /api/admin/draws`                                | Admin  | Draws with member count and status                                       |
| `POST /api/admin/draws`                               | Admin  | Create draw (name, emoji, color, budget, exchange_date)                  |
| `GET /api/admin/draws/{id}`                           | Admin  | Draw details + members (name, seen yes/no, notified) — never pairs       |
| `PATCH /api/admin/draws/{id}`                         | Admin  | Edit draw fields                                                         |
| `DELETE /api/admin/draws/{id}`                        | Admin  | Delete draw (memberships cascade)                                        |
| `POST /api/admin/draws/{id}/members`                  | Admin  | Add people by id (re-runs if already drawn)                              |
| `DELETE /api/admin/draws/{id}/members/{person_id}`    | Admin  | Remove member (re-runs or resets, see §3)                                |
| `POST /api/admin/draws/{id}/run`                      | Admin  | Run or re-run; needs ≥ 3 members                                         |
| `GET /api/admin/draws/{id}/messages`                  | Admin  | "New draw" notice with login + WhatsApp link per member                   |
| `POST /api/admin/draws/{id}/members/{person_id}/notified` | Admin | Mark notice as sent                                                  |
| `GET /api/my/draws`                                   | Person | My cards: draw info, status, my wishlist, my match's wishlist (no name)  |
| `GET /api/my/draws/{draw_id}/match/image?lang=`       | Person | PNG with draw name + match name, `Cache-Control: no-store`; sets `revealed_at` the first time. `lang` = the site's current language (defaults to the person's) |
| `PUT /api/my/draws/{draw_id}/wishlist`                | Person | Save my gift ideas for this draw                                         |

The match's **name** only ever leaves the server inside the image, so it isn't visible in page source or dev tools.

## 5. Authentication and sessions

- Passwords hashed with `bcrypt`; always compared by hash.
- Admin: `ADMIN_USERNAME` + `ADMIN_PASSWORD_HASH` env vars (hash generated by `scripts/hash_admin_password.py`).
- Session: JWT (`PyJWT`) with `sub` (person id or `"admin"`), `role`, `tv` (token_version), 30-day expiry, in an
  `HttpOnly`, `Secure`, `SameSite=Lax` cookie. Stateless, which suits serverless functions.
- Password reset bumps `token_version`, invalidating old cookies, and clears `login_sent_at` (the new login must be sent).
- Status codes: `401 wrong_credentials`, `429 locked`, `401 not_logged_in`, `403 admin_only`.
- The admin account has no lockout (it isn't in the database); bcrypt's cost is the only brake. Use a long password.
- In production the app refuses to start without `PASSWORD_KEY`, `ADMIN_PASSWORD_HASH` and a ≥ 32-char `JWT_SECRET`.
- The username never changes when a person's name is edited, since their login may already have been sent.
- Brute force: after 5 consecutive failures for a username, lock it for 15 minutes (`failed_logins`, `locked_until`
  in the database, since functions have no memory between calls). A successful login resets the counter.
- Same origin for frontend and API: no CORS, cookies just work.
- Secrets: `JWT_SECRET`, `PASSWORD_KEY` (Fernet), only in Vercel (`scripts/generate_secrets.py`).

## 6. Draw algorithm

Shuffle the members with `secrets.SystemRandom` and link each one to the next, the last back to the first. One single
cycle: nobody draws themselves, nobody is left out, and there are no closed pairs (A→B and B→A).
Implemented in `backend/app/services/draw.py` (`make_cycle`, `run_draw`). Each draw is independent: Débora can give to
Marco in "Famiglia Souza" and to Ana in "Amici del Lavoro".

Exclusions (couples who shouldn't draw each other) are out of scope for v1.

## 7. Usernames and passwords

Implemented in `backend/app/services/credentials.py`.

- **Username:** first name, accents and non-letters removed, lowercased ("Lúcia Maria" → `lucia`); add 2, 3, … if
  taken (`luca`, `luca2`).
- **Password:** always 12 lowercase letters: up to 4 letters of the normalized name + two **different** Italian
  Christmas words whose lengths fill the rest (8–11 letters). Picked with `secrets.choice` among all combinations;
  re-picked if already in use. A 4-letter name has 132 possible passwords; shorter names have more.

| Name      | Username | Example password |
| --------- | -------- | ---------------- |
| Luca      | luca     | lucanevepino     |
| Francesca | francesca| franlucegelo     |
| Ugo       | ugo      | ugorennaneve     |
| Al        | al       | alstellapino     |

Word list (no accents, easy to type on a phone):

- 4: neve, pino, dono, luce, gelo, elfo, coro, noce, magi, lume, pace, lana
- 5: renna, palla, festa, abete, babbo, calza, dolce, canto, gioia, mirra, miele, ceppo, gnomo, brina, pigna
- 6: stella, slitta, angelo, regalo, fiocco, cometa, natale, befana, camino, albero
- 7: presepe, pandoro, torrone, campana, candela, vischio, pupazzo

## 8. WhatsApp messages

Free `https://api.whatsapp.com/send?phone=<phone>&text=<message>` links (not `wa.me`, whose redirect turns emoji into "�"); the admin just presses send. Text is built server-side in the
person's language and URL-encoded (emoji included). Site address from `PUBLIC_URL`. Without a phone, the card offers
"Copy message". The greeting is gender-neutral. Opening the WhatsApp link marks the message as sent; the admin can
also tick or untick "sent" by hand (`DELETE …/login-sent`, `DELETE …/notified`). A redraw keeps `notified_at`. Each "·" below is a line break.

**Login message** (once per person, or again after a password reset):

- it: Ciao Luca! 🎅 Ti diamo il benvenuto all'Amico Segreto! Entra qui: {link} · Utente: luca · Password: lucanevepino · Scopri a chi devi fare il regalo… e acqua in bocca! 🤫🎁
- pt: Oi, Luca! 🎅 Boas-vindas ao Amico Segreto, o nosso amigo secreto! Entra aqui: {link} · Usuário: luca · Senha: lucanevepino · Descubra quem você tirou… e bico calado! 🤫🎁
- en: Hi Luca! 🎅 Welcome to Amico Segreto, our Secret Santa! Log in here: {link} · Username: luca · Password: lucanevepino · Find out who you're buying for… and keep it secret! 🤫🎁

**New draw notice** (per membership, sent from the draw page; always includes the login, so nobody has to find an older message):

- it: Nuovo sorteggio: {emoji} {draw}! Entra qui: {link} · Utente: luca · Password: lucanevepino · Scopri a chi devi fare il regalo… e acqua in bocca! 🤫🎁
- pt: Novo sorteio: {emoji} {draw}! Entra aqui: {link} · Usuário: luca · Senha: lucanevepino · Descubra quem você tirou… e bico calado! 🤫🎁
- en: New draw: {emoji} {draw}! Log in here: {link} · Username: luca · Password: lucanevepino · Find out who you're buying for… and keep it secret! 🤫🎁

## 9. Languages

- `react-i18next`, one file per language: `frontend/src/i18n/locales/{it,pt,en}.json`.
- Preference: saved choice (localStorage) → the person's `lang` after login → Italian.
- Flags as inline SVG (Windows renders flag emoji as letters), with `aria-label`s.
- Server-side text only in: WhatsApp messages, the match image, and error codes (translated by the frontend).
- Each language written naturally, not word-for-word:

| Text              | it                                  | pt                              | en                                   |
| ----------------- | ----------------------------------- | ------------------------------- | ------------------------------------ |
| Reveal button     | Scarta il regalo!                   | Abre o presente!                | Unwrap it!                           |
| Above the name    | Il tuo amico segreto è…             | Você tirou…                     | You're buying for…                   |
| Gift ideas        | Idee regalo                         | Sugestões de presente           | Gift ideas                           |
| Not drawn yet     | In attesa del sorteggio             | Aguardando o sorteio            | Waiting for the draw                 |
| Wrong credentials | Ops, utente o password sbagliati    | Ops, usuário ou senha errados   | Oops, wrong username or password     |

## 10. Match image and visuals

- Pillow draws an 800×500 PNG: dark green with snowflakes, the **draw name** as a header (no emoji: color emoji
  fonts are ~10 MB and Pillow renders them poorly), "Il tuo amico
  segreto è…" in the person's language, and the match's name large in gold. Long names shrink to fit, then wrap onto two lines.
- Fonts are committed in `backend/app/assets/fonts/` with their licenses: Mountains of Christmas Bold (Apache 2.0)
  for the phrase and the name, Nunito (OFL) for the header. Vercel has no system fonts.
- `Cache-Control: no-store`.
- Reveal: tap → fetch image → object URL → lid pops, ribbon unties (Framer Motion) → gold ring empties over 30 s with
  a star running around it → card goes back in the box and the object URL is revoked. Tap again to repeat.
- Site fonts: the same two, as Latin-subset woff2 in `frontend/src/assets/fonts/` (~100 KB). Titles and draw names
  use Mountains of Christmas (`.title`, `font-display`), everything else Nunito.
- Cards (`.card`) are nearly opaque so the snow never crosses text. Keyboard focus shows a gold outline.
- Link preview (WhatsApp etc.): Open Graph tags in `index.html` and `frontend/public/og.png` (1200×630, made by
  `scripts/make_og_image.py`). Absolute URLs come from `PUBLIC_URL` at build time (`vite.config.ts`).
- Palette: pine green background, gift red, gold highlights, cream text. Snow on a canvas, disabled with
  `prefers-reduced-motion`. Festive display font for titles/names, rounded readable font elsewhere.

## 11. Repository and deploy

```text
backend/app/   main.py (Vercel entrypoint), api/, core/ (config, db), services/, models.py, schemas.py
backend/migrations/   Alembic
backend/tests/
frontend/      React + Vite + TS
scripts/       hash_admin_password.py, generate_secrets.py
docs/PLAN.md   this file
```

- `pyproject.toml` → `[tool.vercel] entrypoint = "backend.app.main:app"`.
- `main.py` serves the React build with `app.frontend("/", directory="frontend/dist", fallback="index.html")`; files
  go to the CDN, `/api` goes to the function, unknown paths fall back to `index.html`.
- `vercel.json` builds the frontend. Migrations are run manually against Neon for now:
  `DATABASE_URL=... uv run alembic upgrade head`.
- Neon via the Vercel integration (creates `DATABASE_URL`); use the pooled connection.
- Env vars: `DATABASE_URL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH`, `JWT_SECRET`, `PASSWORD_KEY`, `PUBLIC_URL`,
  `ENVIRONMENT=production`.
- Free limits: Neon Free (0.5–1 GB, sleeps after 5 min idle, < 1 s wake-up); Vercel Hobby (personal, non-commercial).

## 12. Implementation phases

Each phase ends with something deployed on Vercel that Alan can open and test.

| Phase | Scope                                                                                                                  | Status      |
| ----- | ---------------------------------------------------------------------------------------------------------------------- | ----------- |
| 0     | Scaffold; confirm FastAPI + React build work together on Vercel; Neon connected; migrations applied                    | Done: https://amico-segreto.vercel.app |
| 1     | Auth (login, logout, `/api/me`, lockout, JWT cookie) + **People** admin (CRUD, credentials, password reset)            | Done (local) |
| 2     | **Draws** admin: CRUD, member picker, run/re-run, remove member/person rules                                           | Done (local) |
| 3     | Person side: **My draws** cards, match image, reveal animation, per-draw wishlists                                     | Done (local) |
| 4     | WhatsApp: login message + new draw notice, sent/notified tracking; full IT/PT/EN copy review                           | Done (local) |
| 5     | Visual polish (gift animation, snow, fonts), accessibility, mobile testing, launch                                     | Done (local) |

## 13. Open questions

None block work; the default in brackets is what we do without an answer.

- Exclusions inside a draw, e.g. couples. [Later]
- Custom domain or the free `*.vercel.app`. [Free: amico-segreto.vercel.app; the old secret-santa-cyan-eight.vercel.app still works]
- Keep a history of past pairs when re-running? [No — re-run overwrites]
