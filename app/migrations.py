"""Lightweight schema additions for existing databases (SQLite / MySQL)."""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_event_extra_columns(engine: Engine) -> None:
    """Add optional event metadata columns if missing (safe to run every startup)."""
    try:
        inspector = inspect(engine)
        if "events" not in inspector.get_table_names():
            return
        existing = {c["name"] for c in inspector.get_columns("events")}
    except Exception:
        return

    dialect = engine.dialect.name
    # VARCHAR works for sqlite + mysql; PostgreSQL also accepts VARCHAR in raw SQL
    alters: list[str] = []
    if "organizer" not in existing:
        alters.append("ALTER TABLE events ADD COLUMN organizer VARCHAR(120)")
    if "contact_email" not in existing:
        alters.append("ALTER TABLE events ADD COLUMN contact_email VARCHAR(100)")
    if "event_type" not in existing:
        alters.append("ALTER TABLE events ADD COLUMN event_type VARCHAR(50)")
    if "duration" not in existing:
        alters.append("ALTER TABLE events ADD COLUMN duration VARCHAR(80)")
    if "poster_url" not in existing:
        alters.append("ALTER TABLE events ADD COLUMN poster_url VARCHAR(255)")

    if not alters:
        return

    with engine.begin() as conn:
        for stmt in alters:
            try:
                conn.execute(text(stmt))
            except Exception:
                if dialect == "sqlite":
                    continue
                raise
