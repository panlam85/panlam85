from __future__ import annotations

from datetime import datetime

from ..aw_client import AWClient, default_hostname
from ._time import iso


def top_apps(
    client: AWClient,
    start: datetime,
    end: datetime,
    hostname: str | None = None,
) -> list[dict]:
    """Return per-app active time using the standard AW AQL recipe:
    filter window events by AFK status=not-afk, then merge by app.
    """
    host = hostname or default_hostname()
    aql = f"""
        afk = query_bucket(find_bucket("aw-watcher-afk_{host}"));
        events = query_bucket(find_bucket("aw-watcher-window_{host}"));
        events = filter_period_intersect(events, filter_keyvals(afk, "status", ["not-afk"]));
        events = merge_events_by_keys(events, ["app"]);
        events = sort_by_duration(events);
        RETURN = events;
    """
    period = f"{iso(start)}/{iso(end)}"
    results = client.query(aql, [period])
    if not results:
        return []
    return results[0] or []
