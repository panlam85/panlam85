from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

from ..aw_client import AWClient, default_hostname
from ._time import iso, parse_event_ts


@dataclass
class Session:
    id: int
    start: str   # ISO8601
    end: str
    duration_seconds: float

    def to_dict(self) -> dict:
        return asdict(self)


def list_sessions(
    client: AWClient,
    start: datetime,
    end: datetime,
    gap_seconds: int = 900,
    hostname: str | None = None,
) -> list[Session]:
    """Derive sessions from the AFK bucket.

    A "session" is a contiguous run of `status=not-afk` events with gaps shorter
    than `gap_seconds` between them. The session boundary is the first not-afk
    event's timestamp through the end of the last contiguous not-afk event.
    """
    bucket = f"aw-watcher-afk_{hostname or default_hostname()}"
    events = client.get_events(bucket, start=iso(start), end=iso(end))
    events.sort(key=lambda e: e["timestamp"])

    sessions: list[Session] = []
    current_start: datetime | None = None
    current_end: datetime | None = None
    gap = timedelta(seconds=gap_seconds)

    for ev in events:
        if (ev.get("data") or {}).get("status") != "not-afk":
            continue
        ts = parse_event_ts(ev["timestamp"])
        end_ts = ts + timedelta(seconds=float(ev.get("duration") or 0))
        if current_start is None:
            current_start, current_end = ts, end_ts
            continue
        assert current_end is not None
        if ts - current_end > gap:
            sessions.append(_make_session(len(sessions) + 1, current_start, current_end))
            current_start, current_end = ts, end_ts
        else:
            current_end = max(current_end, end_ts)

    if current_start is not None and current_end is not None:
        sessions.append(_make_session(len(sessions) + 1, current_start, current_end))
    return sessions


def _make_session(sid: int, start: datetime, end: datetime) -> Session:
    return Session(
        id=sid,
        start=iso(start),
        end=iso(end),
        duration_seconds=(end - start).total_seconds(),
    )
