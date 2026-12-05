"""FastAPI entrypoint.

Vercel finds `app` through `[tool.vercel] entrypoint` in pyproject.toml.
API routes live under /api; everything else is the compiled React app.
"""

from pathlib import Path

from fastapi import FastAPI

from backend.app.api import admin_draws, admin_people, auth, health, my_draws
from backend.app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Amico Segreto",
    docs_url=None if settings.is_production else "/api/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/api/openapi.json",
)

app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(admin_people.router, prefix="/api")
app.include_router(admin_draws.router, prefix="/api")
app.include_router(my_draws.router, prefix="/api")

# The React build (frontend/dist). Routes above win; unknown paths such as
# /admin fall back to index.html so React Router can handle them.
if Path("frontend/dist").is_dir():
    app.frontend("/", directory="frontend/dist", fallback="index.html")
