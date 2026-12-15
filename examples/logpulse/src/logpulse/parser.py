"""Log parsing utilities for LogPulse.

Provides structured parsing of whitespace-delimited ``key=value`` service log
lines and log files using only the Python standard library.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
import os
from pathlib import Path
import shlex
from typing import Final

_REQUIRED_FIELDS: Final[frozenset[str]] = frozenset(
    {"service", "path", "status", "latency_ms"}
)


@dataclass(frozen=True)
class LogEntry:
    """Immutable representation of a single parsed log entry.

    Attributes:
        timestamp: Log timestamp string as recorded in the log line.
        level: Uppercase log severity level (e.g., ``INFO``, ``WARN``, ``ERROR``).
        service: Originating service name.
        path: Request endpoint or resource path.
        status: HTTP status code in the range ``100`` to ``599``.
        latency_ms: Non-negative request latency in milliseconds.
        user: Associated user identifier, defaulting to ``"anonymous"``.
        msg: Optional log message body, defaulting to an empty string.
    """

    timestamp: str
    level: str
    service: str
    path: str
    status: int
    latency_ms: int
    user: str
    msg: str


def parse_line(line: str) -> LogEntry | None:
    """Parse a single whitespace-delimited key=value log line.

    Lines that are empty, have unbalanced quotes, lack required fields
    (``service``, ``path``, ``status``, ``latency_ms``), contain blank required
    string values, or have invalid/out-of-range numeric fields are treated as
    malformed and return ``None``.

    Args:
        line: Raw log line string to parse.

    Returns:
        A parsed ``LogEntry`` when the line is valid, or ``None`` if the line
        is blank or malformed.

    Raises:
        TypeError: If ``line`` is not a ``str``.
    """
    if not isinstance(line, str):
        raise TypeError(f"line must be a str, got {type(line).__name__}")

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
    kv: dict[str, str] = {}
    for token in tokens[2:]:
        if "=" in token:
            key, val = token.split("=", 1)
            if key:
                kv[key] = val

    if not _REQUIRED_FIELDS.issubset(kv.keys()):
        return None

    service = kv["service"].strip()
    path_value = kv["path"].strip()
    if not service or not path_value:
        return None

    try:
        status = int(kv["status"])
        latency_ms = int(kv["latency_ms"])
    except ValueError:
        return None

    if latency_ms < 0 or not (100 <= status <= 599):
        return None

    return LogEntry(
        timestamp=timestamp,
        level=level,
        service=service,
        path=path_value,
        status=status,
        latency_ms=latency_ms,
        user=kv.get("user", "anonymous"),
        msg=kv.get("msg", ""),
    )


def _validate_log_file_path(file_path: str | os.PathLike[str]) -> Path:
    if not isinstance(file_path, (str, os.PathLike)):
        raise TypeError(
            f"file_path must be a str or os.PathLike, got {type(file_path).__name__}"
        )

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Log file not found: {path}")
    if path.is_dir():
        raise IsADirectoryError(f"Expected a log file, got directory: {path}")
    return path


def _stream_log_entries(
    path: Path,
    *,
    encoding: str = "utf-8",
    errors: str = "strict",
    on_malformed: Callable[[int, str], None] | None = None,
) -> Iterator[LogEntry]:
    with path.open("r", encoding=encoding, errors=errors) as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            if not raw_line.strip():
                continue
            entry = parse_line(raw_line)
            if entry is None:
                if on_malformed is not None:
                    on_malformed(line_no, raw_line.rstrip("\r\n"))
                continue
            yield entry


def iter_parse_file(
    file_path: str | os.PathLike[str],
    *,
    encoding: str = "utf-8",
    errors: str = "strict",
    on_malformed: Callable[[int, str], None] | None = None,
) -> Iterator[LogEntry]:
    """Stream and parse log lines lazily from a log file.

    Validates ``file_path`` and ``on_malformed`` eagerly, then yields valid
    ``LogEntry`` instances line by line without loading the file into memory.

    Args:
        file_path: Path to the log file to stream.
        encoding: Text encoding for file decoding. Defaults to ``"utf-8"``.
        errors: Decoding error policy for ``Path.open``. Defaults to ``"strict"``.
        on_malformed: Optional ``(line_no, line)`` callback for malformed
            non-empty lines (1-based ``line_no``, trailing newlines stripped).

    Returns:
        An iterator yielding valid ``LogEntry`` instances in file order.

    Raises:
        TypeError: If ``file_path`` or ``on_malformed`` has an invalid type.
        FileNotFoundError: If ``file_path`` does not exist.
        IsADirectoryError: If ``file_path`` refers to a directory.
        UnicodeDecodeError: During iteration if decoding fails.
        OSError: During iteration if the file cannot be opened or read.
    """
    path = _validate_log_file_path(file_path)
    if on_malformed is not None and not callable(on_malformed):
        raise TypeError(
            f"on_malformed must be callable or None, got {type(on_malformed).__name__}"
        )
    return _stream_log_entries(
        path,
        encoding=encoding,
        errors=errors,
        on_malformed=on_malformed,
    )


def parse_file(
    file_path: str | os.PathLike[str],
    *,
    encoding: str = "utf-8",
    errors: str = "strict",
) -> tuple[list[LogEntry], int]:
    """Read and parse all log lines from a log file.

    Blank or whitespace-only lines are ignored and do not increment the
    malformed line counter.

    Args:
        file_path: Path to the log file to read.
        encoding: Text encoding for file decoding. Defaults to ``"utf-8"``.
        errors: Decoding error policy for ``Path.open``. Defaults to ``"strict"``.

    Returns:
        A tuple ``(entries, malformed_count)`` of valid ``LogEntry`` instances
        and the number of non-empty lines that failed parsing.

    Raises:
        TypeError: If ``file_path`` is not a ``str`` or ``os.PathLike``.
        FileNotFoundError: If ``file_path`` does not exist.
        IsADirectoryError: If ``file_path`` refers to a directory.
        UnicodeDecodeError: If file decoding fails under ``encoding``/``errors``.
        OSError: If the file cannot be opened or read.
    """
    malformed_count = 0

    def _count_malformed(_line_no: int, _raw_line: str) -> None:
        nonlocal malformed_count
        malformed_count += 1

    entries = list(
        iter_parse_file(
            file_path,
            encoding=encoding,
            errors=errors,
            on_malformed=_count_malformed,
        )
    )
    return entries, malformed_count
