from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "default.yaml"
LOCAL_PATH = Path(__file__).resolve().parents[2] / "config" / "local.yaml"
DENYLIST_PATH = Path(__file__).resolve().parents[2] / "config" / "denylist.yaml"


@dataclass
class AWServerConfig:
    base_url: str = "http://localhost:5600"
    client_name: str = "aw-watcher-shell"


@dataclass
class ShellWatcherConfig:
    poll_seconds: float = 2.0
    state_path: str = "~/.local/state/aw-watcher-shell/state.json"
    redact_patterns: list[str] = field(default_factory=list)

    def expanded_state_path(self) -> Path:
        return Path(os.path.expanduser(self.state_path))


@dataclass
class AgentQueryConfig:
    session_gap_seconds: int = 900


@dataclass
class Config:
    aw_server: AWServerConfig
    shell_watcher: ShellWatcherConfig
    agent_query: AgentQueryConfig


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: Path | None = None) -> Config:
    """Load default config, then overlay local.yaml and denylist.yaml if present."""
    raw: dict = {}
    for p in (path or DEFAULT_PATH, LOCAL_PATH):
        if p.exists():
            with p.open() as f:
                loaded = yaml.safe_load(f) or {}
                raw = _deep_merge(raw, loaded)
    if DENYLIST_PATH.exists():
        with DENYLIST_PATH.open() as f:
            dl = yaml.safe_load(f) or {}
        if "redact_patterns" in dl:
            raw.setdefault("shell_watcher", {})["redact_patterns"] = dl["redact_patterns"]

    aw = raw.get("aw_server", {})
    sw = raw.get("shell_watcher", {})
    aq = raw.get("agent_query", {})
    return Config(
        aw_server=AWServerConfig(**aw),
        shell_watcher=ShellWatcherConfig(**sw),
        agent_query=AgentQueryConfig(**aq),
    )
