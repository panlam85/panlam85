from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime

from ..aw_client import AWClient, default_hostname
from ..shell_watcher.runner import bucket_id_for as shell_bucket_for
from ._time import iso


@dataclass
class TimelineItem:
    ts: str             # ISO8601
    kind: str           # 'window' | 'web' | 'shell' | 'afk'
    duration: float
    data: dict

    def to_dict(self) -> dict:
        return asdict(self)


def timeline(
    client: AWClient,
    start: datetime,
    end: datetime,
    hostname: str | None = None,
) -> list[TimelineItem]:
    """Merge window + web + shell + afk events from AW into one time-sorted list."""
    host = hostname or default_hostname()
    sources = {
        "window": f"aw-watcher-window_{host}",
        "afk": f"aw-watcher-afk_{host}",
        "shell": shell_bucket_for(host),
    }
    items: list[TimelineItem] = []
    buckets = client.list_buckets() or {}

    for kind, bucket_id in sources.items():
        if bucket_id not in buckets:
            continue
        for ev in client.get_events(bucket_id, start=iso(start), end=iso(end)):
            items.append(
                TimelineItem(
                    ts=ev["timestamp"],
                    kind=kind,
                    duration=float(ev.get("duration") or 0),
                    data=ev.get("data") or {},
                )
            )

    # Browser buckets aren't named after hostname only; pick anything aw-watcher-web-*.
    for bucket_id in buckets:
        if bucket_id.startswith("aw-watcher-web"):
            for ev in client.get_events(bucket_id, start=iso(start), end=iso(end)):
                items.append(
                    TimelineItem(
                        ts=ev["timestamp"],
                        kind="web",
                        duration=float(ev.get("duration") or 0),
                        data=ev.get("data") or {},
                    )
                )

    items.sort(key=lambda x: x.ts)
    return items
