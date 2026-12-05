"""Database engine and session factory."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    # Serverless functions start and stop often: keep the local pool tiny and
    # rely on Neon's pooled endpoint for connection reuse.
    return create_engine(get_settings().sqlalchemy_url, pool_pre_ping=True, pool_size=1, max_overflow=2)


def get_session() -> Iterator[Session]:
    """FastAPI dependency that yields a session and closes it afterwards."""
    factory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    with factory() as session:
        yield session
