# Secret Santa — Amico Segreto 🎁

A small, festive Secret Santa web app. The admin adds the participants, runs the draw and sends each person their login over WhatsApp. Each participant logs in, unwraps a gift to see who they're buying for (for 30 seconds), and writes gift ideas for whoever drew them.

The site is called **Amico Segreto**, opens in Italian by default, and can switch to Portuguese or English at any time.

## Stack

| Layer    | Tech                                                                 |
| -------- | -------------------------------------------------------------------- |
| Backend  | Python 3.14, FastAPI, Pydantic, SQLAlchemy 2, Alembic, psycopg 3     |
| Frontend | React, Vite, TypeScript, Tailwind CSS, react-i18next, Framer Motion  |
| Database | Postgres on [Neon](https://neon.tech) (free tier)                    |
| Hosting  | [Vercel](https://vercel.com): FastAPI as a function, React on the CDN |
| Tooling  | [uv](https://docs.astral.sh/uv/), pytest, ruff                       |

## Project layout

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app (Vercel entrypoint), serves /api and the React build
│   │   ├── api/             # Route modules
│   │   ├── core/            # Settings and database
│   │   ├── services/        # Draw algorithm, username/password generation
│   │   ├── models.py        # SQLAlchemy models
│   │   └── schemas.py       # Pydantic request/response models
│   ├── migrations/          # Alembic
│   └── tests/
├── frontend/                # React + Vite + TypeScript
├── scripts/                 # Helpers: admin password hash, secret generation
├── pyproject.toml           # Python deps, [tool.vercel] entrypoint, ruff and pytest config
└── vercel.json              # Build command for the frontend
```

## Local development

Requirements: [uv](https://docs.astral.sh/uv/) and Node.js 22+.

```bash
# Database: a local Postgres (any will do; this one runs in Docker/OrbStack)
docker run -d --name secret-santa-db -p 5432:5432 \
  -e POSTGRES_USER=santa -e POSTGRES_PASSWORD=santa -e POSTGRES_DB=secret_santa postgres:18

# Backend
uv sync
cp .env.example .env        # then fill in the values; locally:
                            # DATABASE_URL=postgresql://santa:santa@localhost:5432/secret_santa
uv run alembic upgrade head # create the tables
uv run fastapi dev backend/app/main.py

# Frontend (in another terminal)
cd frontend
npm install
npm run dev                 # http://localhost:5173, proxies /api to :8000
```

Quality checks:

```bash
uv run ruff check .
uv run ruff format .
uv run pytest
```

## Deploying to Vercel

1. Import this repository in Vercel ("Add New Project").
2. Under **Storage**, add Neon. This creates the database and the `DATABASE_URL` variable.
3. Add the other environment variables from [.env.example](.env.example) (`ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH`, `JWT_SECRET`, `PASSWORD_KEY`, `PUBLIC_URL`, `ENVIRONMENT=production`).
4. Run the migrations against Neon once: `DATABASE_URL=... uv run alembic upgrade head`.

From then on, every push to `main` deploys automatically and every branch gets a preview URL.

## How it works

- **Draw:** participants are shuffled and linked in a single cycle, so nobody draws themselves and there are no closed pairs. Uses `secrets.SystemRandom`.
- **Usernames:** the first name, lowercased and without accents (`luca`, `luca2`, …).
- **Passwords:** always 12 letters: up to 4 letters of the name plus two different Italian Christmas words (e.g. `lucanevepino`). Logins lock for 15 minutes after 5 wrong attempts.
- **Privacy:** the admin never sees who drew whom. The match's name only leaves the server as an image.
