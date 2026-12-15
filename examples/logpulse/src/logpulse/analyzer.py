"""Log analysis and report formatting utilities for LogPulse.

Computes error rates, latency aggregates (average and p95), slow request
records, and human-readable text summaries from parsed ``LogEntry`` records.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
import re
from typing import Any, Final, TypedDict

from .parser import LogEntry

_BEARER_TOKEN_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![A-Za-z0-9_])Bearer[ \t]+(?:[A-Za-z0-9._~+/=-]*[A-Za-z0-9_~+/=-])",
    re.IGNORECASE,
)
_EMAIL_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9][A-Za-z0-9._%+-]*@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}(?![A-Za-z0-9])"
)
_SK_TOKEN_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9_-])?(?![A-Za-z0-9_-])",
    re.IGNORECASE,
)


class SlowRequest(TypedDict):
    """Structured summary of a request whose latency met or exceeded the threshold.

    Attributes:
        timestamp: Log timestamp string of the slow request.
        service: Originating service name.
        path: Request endpoint path.
        latency_ms: Observed request latency in milliseconds.
        status: HTTP status code returned for the request.
    """

    timestamp: str
    service: str
    path: str
    latency_ms: int
    status: int


@dataclass
class AnalysisReport:
    """Aggregated diagnostics produced from a collection of log entries.

    Attributes:
        total_entries: Total number of valid log entries analyzed.
        malformed_lines: Count of malformed log lines skipped prior to analysis.
        level_counts: Mapping of normalized uppercase log level to occurrence count.
        service_errors: Mapping of service name to error entry count.
        error_rate_pct: Percentage of error entries rounded to two decimal places.
        avg_latency_ms: Mean latency in milliseconds rounded to two decimal places.
        p95_latency_ms: 95th-percentile latency in milliseconds.
        slow_requests: Requests with latency greater than or equal to the threshold.
        critical_messages: Formatted summary lines for error entries.
    """

    total_entries: int
    malformed_lines: int
    level_counts: dict[str, int]
    service_errors: dict[str, int]
    error_rate_pct: float
    avg_latency_ms: float
    p95_latency_ms: float
    slow_requests: list[SlowRequest]
    critical_messages: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Serialize this report into a plain JSON-compatible dictionary.

        Returns:
            Dictionary representation of all ``AnalysisReport`` fields.
        """
        return asdict(self)


def mask_sensitive_text(text: str) -> str:
    """Mask sensitive credentials and PII such as Bearer tokens and email addresses.

    Replaces ``Bearer <token>`` occurrences (case-insensitive) with
    ``Bearer [REDACTED]`` and email addresses with ``[REDACTED_EMAIL]``.
    Returns an empty string early for ``None`` or empty-string inputs.

    Args:
        text: Input log message or text string to sanitize.

    Returns:
        Sanitized string with Bearer tokens and email addresses masked.

    Raises:
        TypeError: If ``text`` is neither ``str`` nor ``None``.
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__}")
    if not text:
        return ""

    masked = _BEARER_TOKEN_RE.sub("Bearer [REDACTED]", text)
    return _EMAIL_RE.sub("[REDACTED_EMAIL]", masked)


def mask_critical_message(text: str) -> str:
    """Mask Bearer tokens, ``sk-...`` tokens, and email addresses with ``***``.

    Designed for sanitizing ``AnalysisReport.critical_messages`` entries.
    Replaces ``Bearer <token>`` occurrences (case-insensitive) with
    ``Bearer ***``, email addresses with ``***``, and standalone ``sk-...``
    tokens with ``***``. Returns an empty string early for ``None`` or
    empty-string inputs.

    Args:
        text: Input critical message or log field string to sanitize.

    Returns:
        Sanitized string with sensitive credentials and emails masked as ``***``.

    Raises:
        TypeError: If ``text`` is neither ``str`` nor ``None``.
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__}")
    if not text:
        return ""

    masked = _BEARER_TOKEN_RE.sub("Bearer ***", text)
    masked = _EMAIL_RE.sub("***", masked)
    return _SK_TOKEN_RE.sub("***", masked)


def _format_critical_message(entry: LogEntry) -> str:
    """Format and sanitize a single critical error message line.

    Applies ``mask_critical_message`` to ``timestamp``, ``service``, ``path``,
    and ``msg`` as well as the assembled line so no raw tokens or email
    addresses leak into ``AnalysisReport.critical_messages``.

    Args:
        entry: Error ``LogEntry`` record to format.

    Returns:
        Sanitized critical error summary line.
    """
    timestamp = mask_critical_message(entry.timestamp)
    service = mask_critical_message(entry.service)
    path = mask_critical_message(entry.path)
    msg = mask_critical_message(entry.msg)
    return mask_critical_message(
        f"[{timestamp}] {service} {path} status={entry.status}: {msg}"
    )


def _validate_non_negative_int(value: int, name: str) -> None:
    """Ensure that an argument is a non-negative ``int`` (excluding ``bool``).

    Args:
        value: Value to validate.
        name: Parameter name used in error messages.

    Raises:
        TypeError: If ``value`` is a ``bool`` or not an ``int``.
        ValueError: If ``value`` is negative.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value}")


def _percentile(sorted_values: Sequence[int], pct: float) -> float:
    """Compute a nearest-rank rounded-index percentile from sorted integers.

    Args:
        sorted_values: Ascending-sorted sequence of integer measurements.
        pct: Target percentile in the inclusive range ``[0.0, 100.0]``.

    Returns:
        Percentile value as a ``float``, or ``0.0`` if ``sorted_values`` is empty.

    Raises:
        TypeError: If ``pct`` is a ``bool`` or not a real numeric type.
        ValueError: If ``pct`` is outside the range ``[0.0, 100.0]``.
    """
    if isinstance(pct, bool) or not isinstance(pct, (int, float)):
        raise TypeError(f"pct must be a number, got {type(pct).__name__}")
    if not (0.0 <= pct <= 100.0):
        raise ValueError(f"pct must be between 0.0 and 100.0, got {pct}")
    if not sorted_values:
        return 0.0
    idx = int(round((pct / 100.0) * (len(sorted_values) - 1)))
    return float(sorted_values[idx])


def analyze_entries(
    entries: Sequence[LogEntry],
    malformed_lines: int = 0,
    slow_threshold_ms: int = 1000,
) -> AnalysisReport:
    """Aggregate latency, level distribution, and error metrics for log entries.

    An entry is counted as an error when ``entry.status >= 500`` or its
    normalized uppercase level is ``"ERROR"``. An entry is flagged as slow when
    ``entry.latency_ms >= slow_threshold_ms``.

    Args:
        entries: Sequence of ``LogEntry`` records to analyze.
        malformed_lines: Number of malformed lines encountered during parsing.
            Must be non-negative. Defaults to ``0``.
        slow_threshold_ms: Latency threshold in milliseconds used to classify
            slow requests. Must be non-negative. Defaults to ``1000``.

    Returns:
        An ``AnalysisReport`` containing computed statistics and diagnostics.

    Raises:
        TypeError: If ``entries`` is not a sequence of ``LogEntry`` objects, or
            if ``malformed_lines`` / ``slow_threshold_ms`` are not integers.
        ValueError: If ``malformed_lines``, ``slow_threshold_ms``, or any
            entry's ``latency_ms`` is negative.
    """
    if isinstance(entries, (str, bytes, bytearray)) or not isinstance(entries, Sequence):
        raise TypeError(
            f"entries must be a sequence of LogEntry, got {type(entries).__name__}"
        )
    _validate_non_negative_int(malformed_lines, "malformed_lines")
    _validate_non_negative_int(slow_threshold_ms, "slow_threshold_ms")

    total = len(entries)
    level_counter: Counter[str] = Counter()
    service_errors: Counter[str] = Counter()
    latencies: list[int] = []
    slow_requests: list[SlowRequest] = []
    critical_messages: list[str] = []

    error_count = 0
    for idx, entry in enumerate(entries):
        if not isinstance(entry, LogEntry):
            raise TypeError(
                f"entries[{idx}] must be a LogEntry, got {type(entry).__name__}"
            )
        _validate_non_negative_int(entry.latency_ms, f"entries[{idx}].latency_ms")

        level = entry.level.upper()
        level_counter[level] += 1
        latencies.append(entry.latency_ms)

        masked_path = mask_sensitive_text(entry.path)
        if entry.status >= 500 or level == "ERROR":
            error_count += 1
            service_errors[entry.service] += 1
            critical_messages.append(_format_critical_message(entry))
        if entry.latency_ms >= slow_threshold_ms:
            slow_requests.append(
                {
                    "timestamp": entry.timestamp,
                    "service": entry.service,
                    "path": masked_path,
                    "latency_ms": entry.latency_ms,
                    "status": entry.status,
                }
            )

    latencies.sort()
    avg_latency = round(sum(latencies) / total, 2) if total else 0.0
    p95_latency = _percentile(latencies, 95.0)
    error_rate = round((error_count / total) * 100.0, 2) if total else 0.0

    return AnalysisReport(
        total_entries=total,
        malformed_lines=malformed_lines,
        level_counts=dict(level_counter),
        service_errors=dict(service_errors),
        error_rate_pct=error_rate,
        avg_latency_ms=avg_latency,
        p95_latency_ms=p95_latency,
        slow_requests=slow_requests,
        critical_messages=critical_messages,
    )


def format_summary(report: AnalysisReport) -> str:
    """Format an ``AnalysisReport`` into a human-readable multi-line summary.

    Args:
        report: Completed analysis report to format.

    Returns:
        Multi-line summary string suitable for terminal display.

    Raises:
        TypeError: If ``report`` is not an ``AnalysisReport`` instance.
    """
    if not isinstance(report, AnalysisReport):
        raise TypeError(
            f"report must be an AnalysisReport, got {type(report).__name__}"
        )

    lines: list[str] = [
        "=== LogPulse Analysis Summary ===",
        f"Total valid entries : {report.total_entries}",
        f"Malformed lines     : {report.malformed_lines}",
        f"Error rate          : {report.error_rate_pct}%",
        f"Latency (avg / p95) : {report.avg_latency_ms} ms / {report.p95_latency_ms} ms",
        f"Levels              : {report.level_counts}",
        f"Errors by service   : {report.service_errors}",
        f"Slow requests (>=threshold): {len(report.slow_requests)}",
    ]
    for item in report.slow_requests:
        lines.append(
            f"  - SLOW {item['service']} {mask_sensitive_text(item['path'])} ({item['latency_ms']} ms, status={item['status']})"
        )
    if report.critical_messages:
        lines.append("Critical errors:")
        for msg in report.critical_messages:
            lines.append(f"  * {mask_sensitive_text(msg)}")
    return "\n".join(lines)
