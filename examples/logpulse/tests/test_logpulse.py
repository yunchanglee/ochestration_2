from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from logpulse.analyzer import analyze_entries, format_summary
from logpulse.parser import LogEntry, parse_file, parse_line


class TestParser(unittest.TestCase):
    def test_parse_valid_line(self) -> None:
        line = '2026-12-14T09:00:04Z INFO service=auth-api path=/v1/login status=200 latency_ms=48 user=alice@example.com msg="login ok"'
        entry = parse_line(line)
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.service, "auth-api")
        self.assertEqual(entry.status, 200)
        self.assertEqual(entry.latency_ms, 48)
        self.assertEqual(entry.msg, "login ok")

    def test_parse_malformed_line_returns_none(self) -> None:
        self.assertIsNone(parse_line("NOT A VALID LOG LINE"))
        self.assertIsNone(parse_line("2026-12-14T09:00:04Z INFO service=api path=/x status=abc latency_ms=10"))

    def test_parse_file_counts_malformed(self) -> None:
        content = (
            '2026-12-14T09:00:01Z INFO service=api path=/ok status=200 latency_ms=10 msg="ok"\n'
            "BROKEN LINE\n"
            "\n"
        )
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as tf:
            tf.write(content)
            tmp_path = Path(tf.name)
        try:
            entries, malformed = parse_file(tmp_path)
            self.assertEqual(len(entries), 1)
            self.assertEqual(malformed, 1)
        finally:
            tmp_path.unlink(missing_ok=True)


class TestAnalyzer(unittest.TestCase):
    def test_analyze_entries_computes_metrics(self) -> None:
        entries = [
            LogEntry("t1", "INFO", "api", "/ok", 200, 50, "u1", "ok"),
            LogEntry("t2", "ERROR", "order", "/buy", 500, 2100, "u2", "db error"),
        ]
        report = analyze_entries(entries, malformed_lines=1, slow_threshold_ms=1000)
        self.assertEqual(report.total_entries, 2)
        self.assertEqual(report.malformed_lines, 1)
        self.assertEqual(report.error_rate_pct, 50.0)
        self.assertEqual(report.service_errors, {"order": 1})
        self.assertEqual(len(report.slow_requests), 1)
        summary = format_summary(report)
        self.assertIn("LogPulse Analysis Summary", summary)


if __name__ == "__main__":
    unittest.main()
