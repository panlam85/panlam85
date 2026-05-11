from __future__ import annotations

from datetime import datetime, timedelta, timezone

_RELATIVE = {
    "today": lambda now: now.replace(hour=0, minute=0, second=0, microsecond=0),
    "yesterday": lambda now: (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0),
    "now": lambda now: now,
}


def parse_when(s: str, *, now: datetime | None = None) -> datetime:
    """Parse ISO8601 or simple relative forms ('today', '7 days ago', 'yesterday', 'now')."""
    now = now or datetime.now(timezone.utc)
    s = s.strip().lower()
    if s in _RELATIVE:
        return _RELATIVE[s](now)
    if s.endswith(" ago"):
        parts = s[:-4].split()
        if len(parts) == 2 and parts[0].isdigit():
            qty = int(parts[0])
            unit = parts[1].rstrip("s")
            if unit == "day":
                return now - timedelta(days=qty)
            if unit == "hour":
                return now - timedelta(hours=qty)
            if unit == "minute":
                return now - timedelta(minutes=qty)
    # Fallback: ISO8601
    dt = datetime.fromisoformat(s.replace("z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_event_ts(s: str) -> datetime:
    s = s.replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt
