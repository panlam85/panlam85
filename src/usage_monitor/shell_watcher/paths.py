from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HistoryFile:
    shell: str
    path: Path


def discover_history_files() -> list[HistoryFile]:
    """Return the set of history files that exist for the current user."""
    home = Path.home()
    candidates: list[HistoryFile] = []

    if platform.system() == "Windows":
        ps = os.environ.get("APPDATA")
        if ps:
            candidates.append(
                HistoryFile(
                    "powershell",
                    Path(ps) / "Microsoft" / "Windows" / "PowerShell" / "PSReadLine" / "ConsoleHost_history.txt",
                )
            )
    else:
        bash_path = Path(os.environ.get("HISTFILE", str(home / ".bash_history")))
        zsh_path = Path(os.environ.get("HISTFILE", str(home / ".zsh_history")))
        # If $HISTFILE is set we only know one shell's history; still try defaults too.
        candidates.append(HistoryFile("bash", home / ".bash_history"))
        if bash_path != home / ".bash_history":
            candidates.append(HistoryFile("bash", bash_path))
        candidates.append(HistoryFile("zsh", home / ".zsh_history"))
        if zsh_path != home / ".zsh_history":
            candidates.append(HistoryFile("zsh", zsh_path))
        candidates.append(HistoryFile("fish", home / ".local" / "share" / "fish" / "fish_history"))

    seen: set[Path] = set()
    out: list[HistoryFile] = []
    for h in candidates:
        if h.path in seen:
            continue
        seen.add(h.path)
        if h.path.exists():
            out.append(h)
    return out
