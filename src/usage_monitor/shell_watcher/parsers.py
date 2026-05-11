from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class ShellEntry:
    shell: str            # 'bash' | 'zsh' | 'fish' | 'powershell'
    command: str
    epoch: float | None   # None = unknown, caller stamps at ingest


def parse_zsh(text: str) -> Iterator[ShellEntry]:
    """Parse zsh EXTENDED_HISTORY: `: <epoch>:<elapsed>;<cmd>`.

    Commands may continue across lines with a trailing backslash. Plain (non-extended)
    entries fall through as untimed.
    """
    pattern = re.compile(r"^:\s*(\d+):\d+;(.*)$")
    buf: list[str] = []
    epoch: float | None = None
    pending_cmd: str | None = None

    def flush() -> Iterator[ShellEntry]:
        nonlocal pending_cmd, epoch, buf
        if pending_cmd is None and not buf:
            return
        cmd = ("\n".join(buf)).strip() if pending_cmd is None else pending_cmd + ("\n" + "\n".join(buf) if buf else "")
        cmd = cmd.rstrip()
        if cmd:
            yield ShellEntry(shell="zsh", command=cmd, epoch=epoch)
        buf = []
        pending_cmd = None
        epoch = None

    for raw in text.splitlines():
        m = pattern.match(raw)
        if m:
            yield from flush()
            epoch = float(m.group(1))
            cmd = m.group(2)
            if cmd.endswith("\\"):
                pending_cmd = cmd[:-1]
            else:
                pending_cmd = cmd
                yield from flush()
        else:
            # continuation line OR untimed plain entry
            if pending_cmd is not None:
                if raw.endswith("\\"):
                    buf.append(raw[:-1])
                else:
                    buf.append(raw)
                    yield from flush()
            elif raw.strip():
                yield ShellEntry(shell="zsh", command=raw.strip(), epoch=None)
    yield from flush()


def parse_bash(text: str) -> Iterator[ShellEntry]:
    """Parse bash history. With HISTTIMEFORMAT set, entries are preceded by `#<epoch>`."""
    epoch: float | None = None
    for raw in text.splitlines():
        line = raw.rstrip("\n")
        if not line:
            continue
        if line.startswith("#") and line[1:].strip().isdigit():
            epoch = float(line[1:].strip())
            continue
        yield ShellEntry(shell="bash", command=line, epoch=epoch)
        epoch = None


def parse_fish(text: str) -> Iterator[ShellEntry]:
    """Parse fish_history (YAML-ish list of `- cmd:` / `  when:` blocks).

    fish escapes newlines in commands as `\\n`. We unescape them.
    """
    cmd: str | None = None
    when: float | None = None
    for raw in text.splitlines():
        if raw.startswith("- cmd:"):
            if cmd is not None:
                yield ShellEntry(shell="fish", command=_unescape_fish(cmd), epoch=when)
            cmd = raw[len("- cmd:"):].strip()
            when = None
        elif raw.lstrip().startswith("when:"):
            try:
                when = float(raw.split("when:", 1)[1].strip())
            except ValueError:
                when = None
        # ignore `paths:` and other keys
    if cmd is not None:
        yield ShellEntry(shell="fish", command=_unescape_fish(cmd), epoch=when)


def _unescape_fish(s: str) -> str:
    return s.replace("\\n", "\n").replace("\\\\", "\\")


def parse_powershell(text: str) -> Iterator[ShellEntry]:
    """PowerShell PSReadLine history: one command per line, no timestamps."""
    for raw in text.splitlines():
        line = raw.rstrip("\r\n")
        if line.strip():
            yield ShellEntry(shell="powershell", command=line, epoch=None)


PARSERS = {
    "zsh": parse_zsh,
    "bash": parse_bash,
    "fish": parse_fish,
    "powershell": parse_powershell,
}
