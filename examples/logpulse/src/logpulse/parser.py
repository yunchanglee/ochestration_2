from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shlex
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class LogEntry:
    timestamp: str
    level: str
    service: str
    path: str
    status: int
    latency_ms: int
    user: str
    msg: str


def parse_line(line: str) -> Optional[LogEntry]:
    stripped = line.strip()
    if not stripped:
        return None

    try:
        tokens = shlex.split(stripped)
    except ValueError:
        return None

    if len(tokens) < 3:
        return None

    timestamp = tokens[0]
    level = tokens[1].upper()
    kv = {}
    for token in tokens[2:]:
        if "=" in token:
            key, val = token.split("=", 1)
            kv[key] = val

    required = {"service", "path", "status", "latency_ms"}
    if not required.issubset(kv.keys()):
        return None

    try:
        status = int(kv["status"])
        latency_ms = int(kv["latency_ms"])
    except ValueError:
        return None

    return LogEntry(
        timestamp=timestamp,
        level=level,
        service=kv["service"],
        path=kv["path"],
        status=status,
        latency_ms=latency_ms,
        user=kv.get("user", "anonymous"),
        msg=kv.get("msg", ""),
    )


def parse_file(file_path: str | Path) -> Tuple[List[LogEntry], int]:
    path = Path(file_path)
    entries: List[LogEntry] = []
    malformed_count = 0

    with path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            if not raw_line.strip():
                continue
            entry = parse_line(raw_line)
            if entry is None:
                malformed_count += 1
            else:
                entries.append(entry)

    return entries, malformed_count
