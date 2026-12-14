from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, asdict
from typing import Any, Dict, List

from .parser import LogEntry


@dataclass
class AnalysisReport:
    total_entries: int
    malformed_lines: int
    level_counts: Dict[str, int]
    service_errors: Dict[str, int]
    error_rate_pct: float
    avg_latency_ms: float
    p95_latency_ms: float
    slow_requests: List[Dict[str, Any]]
    critical_messages: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _percentile(sorted_values: List[int], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = int(round((pct / 100.0) * (len(sorted_values) - 1)))
    return float(sorted_values[idx])


def analyze_entries(
    entries: List[LogEntry],
    malformed_lines: int = 0,
    slow_threshold_ms: int = 1000,
) -> AnalysisReport:
    total = len(entries)
    level_counts = dict(Counter(e.level for e in entries))
    service_errors: Counter[str] = Counter()
    latencies: List[int] = []
    slow_requests: List[Dict[str, Any]] = []
    critical_messages: List[str] = []

    error_count = 0
    for entry in entries:
        latencies.append(entry.latency_ms)
        if entry.status >= 500 or entry.level == "ERROR":
            error_count += 1
            service_errors[entry.service] += 1
            critical_messages.append(
                f"[{entry.timestamp}] {entry.service} {entry.path} status={entry.status}: {entry.msg}"
            )
        if entry.latency_ms >= slow_threshold_ms:
            slow_requests.append(
                {
                    "timestamp": entry.timestamp,
                    "service": entry.service,
                    "path": entry.path,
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
        level_counts=level_counts,
        service_errors=dict(service_errors),
        error_rate_pct=error_rate,
        avg_latency_ms=avg_latency,
        p95_latency_ms=p95_latency,
        slow_requests=slow_requests,
        critical_messages=critical_messages,
    )


def format_summary(report: AnalysisReport) -> str:
    lines = [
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
            f"  - SLOW {item['service']} {item['path']} ({item['latency_ms']} ms, status={item['status']})"
        )
    if report.critical_messages:
        lines.append("Critical errors:")
        for msg in report.critical_messages:
            lines.append(f"  * {msg}")
    return "\n".join(lines)
