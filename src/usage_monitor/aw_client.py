from __future__ import annotations

import logging
import socket
from typing import Any, Iterable

import requests

log = logging.getLogger(__name__)


class AWClientError(RuntimeError):
    pass


class AWClient:
    """Minimal client for the ActivityWatch v0 REST API.

    Only the endpoints we actually use:
      - GET  /api/0/info
      - GET  /api/0/buckets/
      - GET  /api/0/buckets/<id>
      - POST /api/0/buckets/<id>       (create; idempotent if bucket exists)
      - GET  /api/0/buckets/<id>/events
      - POST /api/0/buckets/<id>/events
      - POST /api/0/query/
    """

    def __init__(self, base_url: str, client_name: str = "usage-monitor", timeout: float = 10.0):
        self.base = base_url.rstrip("/") + "/api/0"
        self.client_name = client_name
        self.timeout = timeout
        self.session = requests.Session()

    # ---- low-level ----
    def _req(self, method: str, path: str, **kw) -> Any:
        url = f"{self.base}{path}"
        try:
            r = self.session.request(method, url, timeout=self.timeout, **kw)
        except requests.RequestException as e:
            raise AWClientError(f"{method} {url} failed: {e}") from e
        if r.status_code == 404:
            raise AWClientError(f"{method} {url} -> 404")
        if not r.ok:
            raise AWClientError(f"{method} {url} -> {r.status_code}: {r.text[:200]}")
        if r.content and r.headers.get("content-type", "").startswith("application/json"):
            return r.json()
        return None

    # ---- info ----
    def info(self) -> dict:
        return self._req("GET", "/info")

    # ---- buckets ----
    def list_buckets(self) -> dict:
        return self._req("GET", "/buckets/")

    def get_bucket(self, bucket_id: str) -> dict | None:
        try:
            return self._req("GET", f"/buckets/{bucket_id}")
        except AWClientError:
            return None

    def create_bucket(self, bucket_id: str, event_type: str, hostname: str | None = None) -> None:
        """Idempotent: returns silently if the bucket already exists."""
        if self.get_bucket(bucket_id) is not None:
            return
        body = {
            "client": self.client_name,
            "type": event_type,
            "hostname": hostname or socket.gethostname(),
        }
        self._req("POST", f"/buckets/{bucket_id}", json=body)

    # ---- events ----
    def post_events(self, bucket_id: str, events: Iterable[dict]) -> None:
        events = list(events)
        if not events:
            return
        self._req("POST", f"/buckets/{bucket_id}/events", json=events)

    def get_events(
        self,
        bucket_id: str,
        start: str | None = None,
        end: str | None = None,
        limit: int | None = None,
    ) -> list[dict]:
        params: dict[str, str | int] = {}
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if limit is not None:
            params["limit"] = limit
        return self._req("GET", f"/buckets/{bucket_id}/events", params=params) or []

    # ---- query ----
    def query(self, aql: str, timeperiods: list[str]) -> list:
        """Execute an AQL query over one or more timeperiods.

        timeperiods are ISO8601 ranges like "2026-05-10/2026-05-11".
        Returns a list of per-timeperiod results.
        """
        body = {"query": aql.splitlines(), "timeperiods": timeperiods}
        return self._req("POST", "/query/", json=body) or []


def default_hostname() -> str:
    return socket.gethostname()
