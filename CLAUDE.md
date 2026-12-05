# CLAUDE.md

Guidance for Claude Code working in this repository. The full product plan is in [docs/PLAN.md](docs/PLAN.md):
read it before starting a feature, and keep it up to date when a decision changes.

## Project

**Amico Segreto** ("Secret Santa"): people are registered once, the admin creates several named draws, adds people to
each, runs each draw independently, and sends logins over WhatsApp. Each person sees one card per draw, unwraps a gift
to see their match (as a server-rendered image, for 30 s), and keeps a wishlist per draw.

## Language rules

- **Everything in the repo is in English:** code, identifiers, comments, commit messages, docs, README.
- **The product UI** defaults to **Italian**, with Portuguese and English. Every user-facing string goes through
  `react-i18next` (`frontend/src/i18n/locales/{it,pt,en}.json`) — never hardcode UI text. Write each language naturally.
- The backend returns error **codes** (e.g. `wrong_credentials`), not sentences; the frontend translates them.
  Server-side text exists only for WhatsApp messages and the match image, in the person's `lang`.
- Talk to Alan (the owner) in Portuguese.

## Stack and tooling

- Python **3.14** (newest Vercel supports), managed with **uv**. Never use the system Python.
- FastAPI + **Pydantic** (request/response models in `backend/app/schemas.py`), SQLAlchemy 2 (typed `Mapped[...]`),
  Alembic, psycopg 3, bcrypt, PyJWT, cryptography (Fernet), Pillow.
- **Type hints everywhere** (ruff's `ANN` rules are on). Use modern syntax: `X | None`, PEP 695 generics.
- Frontend: React + Vite + TypeScript (strict) + Tailwind v4 + react-router + react-i18next + Framer Motion.

## Commands

```bash
uv sync                                   # install deps
uv run ruff check . && uv run ruff format . # lint + format (must be clean before committing)
uv run pytest                             # tests (must pass before committing)
uv run fastapi dev backend/app/main.py    # API on :8000
uv run alembic revision -m "..."          # new migration (write it by hand; keep models.py in sync)
uv run alembic upgrade head               # apply migrations (needs DATABASE_URL)
cd frontend && npm install && npm run dev # UI on :5173, proxies /api to :8000
cd frontend && npm run build              # type-check + build to frontend/dist
```

## Layout

```text
backend/app/main.py        FastAPI app; Vercel entrypoint ([tool.vercel] in pyproject.toml); serves frontend/dist
backend/app/api/           Routers, one module per area (auth, admin_people, admin_draws, my_draws), mounted under /api
backend/app/core/          config.py (pydantic-settings), db.py (engine/session dependency)
backend/app/services/      Pure-ish domain logic: credentials.py, draw.py (+ future: messages, image, auth)
backend/app/models.py      person, draw, membership
backend/app/schemas.py     Pydantic models
backend/migrations/        Alembic (hand-written revisions)
backend/tests/             pytest; SQLite in-memory for model/service tests
frontend/src/              React app
scripts/                   Helper scripts (admin password hash, secrets)
```

## Domain rules (don't break these)

- **Data model:** `person` (one login each) ↔ `membership` ↔ `draw`. The pair lives on the membership
  (`receiver_id`), and so does the per-draw wishlist. See docs/PLAN.md §3.
- **Draw:** single random cycle via `secrets.SystemRandom` (`services/draw.py`). ≥ 3 members. Re-run = clear receivers,
  flush, assign (`run_draw`). Each draw is independent.
- **Removing a member / deleting a person** in a drawn draw: clear that draw's receivers first (the composite FK
  `(draw_id, receiver_id)` has no cascade), delete, then re-run if ≥ 3 members remain, else reset to draft.
- **Privacy:** the admin never sees pairs. The match's name never appears in JSON; it only leaves the server inside the
  PNG from `/api/my/draws/{draw_id}/match/image` (`Cache-Control: no-store`).
- **Credentials:** username = normalized first name (+2, +3…). Password = 12 lowercase letters: up to 4 letters of the
  name + two different Italian Christmas words (`services/credentials.py`). Store bcrypt hash + Fernet-encrypted copy.
- **Auth:** JWT in an HttpOnly, Secure, SameSite=Lax cookie, 30 days, carries `token_version`. Lock a username for
  15 minutes after 5 consecutive failures. Admin comes only from env vars.

## Conventions

- Keep endpoints under `/api`; admin routes under `/api/admin`, person routes under `/api/my`.
- Use timezone-aware datetimes (`datetime.now(UTC)`).
- Every new service gets pytest tests; prefer testing services directly over going through HTTP.
- Migrations are hand-written and must match `models.py`; check with `uv run alembic upgrade head --sql`.
- Secrets never go in the repo: `.env` is git-ignored; `.env.example` documents every variable.
- Commit messages in English, imperative mood. Don't push without Alan's OK.
