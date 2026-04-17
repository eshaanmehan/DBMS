"""UI helpers: readable event titles, time formatting, status badges (viva-friendly)."""

from __future__ import annotations

import re
from typing import Any

_FALLBACK_TITLES = [
    "Tech Symposium 2026",
    "AI & Data Science Workshop",
    "Cultural Fest 2026",
    "Hackathon Registration Drive",
    "Career Guidance Seminar",
    "Innovation Expo 2026",
]

_AUTO_GENERATED_NAME = re.compile(r"^Event-[a-f0-9]{6,12}$", re.IGNORECASE)


def event_display_title(event: Any) -> str:
    """Prefer admin-entered name; hide ugly auto-test names with stable fallbacks."""
    raw = (getattr(event, "event_name", None) or "").strip()
    if not raw or _AUTO_GENERATED_NAME.match(raw):
        eid = getattr(event, "event_id", None) or 0
        return _FALLBACK_TITLES[eid % len(_FALLBACK_TITLES)]
    return raw


def format_event_time(event: Any) -> str:
    st = getattr(event, "start_time", None)
    et = getattr(event, "end_time", None)
    if st is None or et is None:
        return "—"
    if hasattr(st, "strftime"):
        return f"{st.strftime('%H:%M')} – {et.strftime('%H:%M')}"
    return f"{st} – {et}"


def event_status_badge(event: Any, registered_count: int) -> dict[str, str]:
    """Return Bootstrap 5 badge class suffix (e.g. 'primary') and label."""
    status = getattr(event, "status", "") or ""
    if status == "Cancelled":
        return {"bg": "secondary", "label": "Cancelled"}
    if status == "Completed":
        return {"bg": "success", "label": "Completed"}
    if status == "Ongoing":
        return {"bg": "info", "label": "Ongoing"}
    cap = int(getattr(event, "max_capacity", 0) or 0)
    if registered_count >= cap > 0:
        return {"bg": "danger", "label": "Full"}
    if status == "Upcoming":
        return {"bg": "primary", "label": "Upcoming"}
    return {"bg": "primary", "label": status or "Open"}
