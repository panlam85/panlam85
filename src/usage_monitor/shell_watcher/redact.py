from __future__ import annotations

import re
from typing import Iterable


class Redactor:
    def __init__(self, patterns: Iterable[str]):
        self._compiled = [re.compile(p) for p in patterns]

    def is_redacted(self, command: str) -> bool:
        return any(p.search(command) for p in self._compiled)
