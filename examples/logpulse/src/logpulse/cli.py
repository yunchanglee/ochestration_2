from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyzer import analyze_entries, format_summary
from .parser import parse_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logpulse",
        description="Parse service logs and generate latency/error diagnostics.",
    )
    parser.add_argument("logfile", help="Path to the log file to analyze")
    parser.add_argument(
        "--slow-ms",
        type=int,
        default=1000,
        help="Latency threshold in milliseconds to flag slow requests (default: 1000)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output analysis report as JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    log_path = Path(args.logfile)
    if not log_path.exists():
        print(f"Error: log file not found: {log_path}", file=sys.stderr)
        return 1

    entries, malformed = parse_file(log_path)
    report = analyze_entries(entries, malformed_lines=malformed, slow_threshold_ms=args.slow_ms)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(format_summary(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
