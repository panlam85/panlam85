from __future__ import annotations

import logging
import signal
import socket
import threading
import time
from datetime import datetime, timezone

from ..aw_client import AWClient, AWClientError
from ..config import Config
from .parsers import PARSERS, ShellEntry
from .paths import HistoryFile, discover_history_files
from .redact import Redactor
from .state import WatcherState

log = logging.getLogger(__name__)

BUCKET_TYPE = "shell.command"


def bucket_id_for(hostname: str | None = None) -> str:
    return f"aw-watcher-shell_{hostname or socket.gethostname()}"


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def _to_event(entry: ShellEntry, fallback_epoch: float) -> dict:
    ts = entry.epoch if entry.epoch is not None else fallback_epoch
    return {
        "timestamp": _iso(ts),
        "duration": 0,
        "data": {
            "shell": entry.shell,
            "command": entry.command,
            "stamped_at_ingest": entry.epoch is None,
        },
    }


class ShellWatcherRunner:
    def __init__(self, cfg: Config, client: AWClient | None = None):
        self.cfg = cfg
        self.client = client or AWClient(cfg.aw_server.base_url, cfg.aw_server.client_name)
        self.state = WatcherState(cfg.shell_watcher.expanded_state_path())
        self.redactor = Redactor(cfg.shell_watcher.redact_patterns)
        self.bucket_id = bucket_id_for()
        self._stop = threading.Event()

    def _ensure_bucket(self) -> None:
        self.client.create_bucket(self.bucket_id, BUCKET_TYPE)

    def _tick(self, files: list[HistoryFile]) -> int:
        """Read one round of any new bytes across known history files. Returns event count posted."""
        events: list[dict] = []
        now = time.time()
        for h in files:
            try:
                text, _ = self.state.read_new_text(h.path)
            except OSError as e:
                log.warning("read %s failed: %s", h.path, e)
                continue
            if not text:
                continue
            parser = PARSERS.get(h.shell)
            if parser is None:
                continue
            for entry in parser(text):
                if not entry.command.strip():
                    continue
                if self.redactor.is_redacted(entry.command):
                    continue
                events.append(_to_event(entry, now))

        if events:
            try:
                self.client.post_events(self.bucket_id, events)
                log.info("posted %d events to %s", len(events), self.bucket_id)
            except AWClientError as e:
                log.warning("post_events failed (will retry next tick): %s", e)
                return 0
            self.state.save()
        return len(events)

    def run(self) -> None:
        self._ensure_bucket()
        files = discover_history_files()
        if not files:
            log.warning("no shell history files discovered; idle loop")
        else:
            log.info("watching: %s", ", ".join(f"{h.shell}:{h.path}" for h in files))

        # Trap SIGINT/SIGTERM for clean shutdown.
        signal.signal(signal.SIGINT, lambda *_: self._stop.set())
        signal.signal(signal.SIGTERM, lambda *_: self._stop.set())

        interval = self.cfg.shell_watcher.poll_seconds
        while not self._stop.is_set():
            try:
                self._tick(files)
            except Exception as e:  # don't die on transient errors
                log.exception("tick failed: %s", e)
            self._stop.wait(interval)
        log.info("shell-watcher stopped")
