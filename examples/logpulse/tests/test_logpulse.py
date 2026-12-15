"""Unit and integration tests for the LogPulse parser and analyzer."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from logpulse import (
    AnalysisReport,
    LogEntry,
    SlowRequest,
    analyze_entries,
    format_summary,
    mask_sensitive_text,
    parse_file,
    parse_line,
)
from logpulse.analyzer import _percentile, mask_critical_message

_SAMPLE_LOG_PATH = Path(__file__).resolve().parent.parent / "sample_logs" / "app_sample.log"


class TestParser(unittest.TestCase):
    """Unit tests for ``logpulse.parser``."""

    def test_parse_valid_line(self) -> None:
        line = '2026-12-14T09:00:04Z INFO service=auth-api path=/v1/login status=200 latency_ms=48 user=alice@example.com msg="login ok"'
        entry = parse_line(line)
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.timestamp, "2026-12-14T09:00:04Z")
        self.assertEqual(entry.level, "INFO")
        self.assertEqual(entry.service, "auth-api")
        self.assertEqual(entry.path, "/v1/login")
        self.assertEqual(entry.status, 200)
        self.assertEqual(entry.latency_ms, 48)
        self.assertEqual(entry.user, "alice@example.com")
        self.assertEqual(entry.msg, "login ok")

    def test_parse_line_normalizes_level_defaults_and_embedded_equals(self) -> None:
        line = '2026-12-14T09:00:04Z warn service=search path=/v1/items?q=a=b status=200 latency_ms=0 msg="k=v"'
        entry = parse_line(line)
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.level, "WARN")
        self.assertEqual(entry.path, "/v1/items?q=a=b")
        self.assertEqual(entry.latency_ms, 0)
        self.assertEqual(entry.user, "anonymous")
        self.assertEqual(entry.msg, "k=v")

        minimal = "2026-12-14T09:00:04Z info service=api path=/ping status=100 latency_ms=1"
        minimal_entry = parse_line(minimal)
        self.assertIsNotNone(minimal_entry)
        assert minimal_entry is not None
        self.assertEqual(minimal_entry.level, "INFO")
        self.assertEqual(minimal_entry.status, 100)
        self.assertEqual(minimal_entry.user, "anonymous")
        self.assertEqual(minimal_entry.msg, "")

    def test_parse_line_blank_returns_none(self) -> None:
        self.assertIsNone(parse_line(""))
        self.assertIsNone(parse_line("   \t\n  "))

    def test_parse_malformed_line_returns_none(self) -> None:
        malformed_lines = [
            "NOT A VALID LOG LINE",
            "2026-12-14T09:00:04Z INFO",
            "2026-12-14T09:00:04Z INFO service=api path=/x status=abc latency_ms=10",
            "2026-12-14T09:00:04Z INFO service=api path=/x status=200 latency_ms=fast",
            '2026-12-14T09:00:04Z INFO service=api path=/x status=200 latency_ms=10 msg="unclosed quote',
            "2026-12-14T09:00:04Z INFO service=api path=/x status=200",
            "2026-12-14T09:00:04Z INFO service= path=/x status=200 latency_ms=10",
            "2026-12-14T09:00:04Z INFO service=api path= status=200 latency_ms=10",
            "2026-12-14T09:00:04Z INFO =orphan service=api path=/x status=99 latency_ms=10",
            "2026-12-14T09:00:04Z INFO service=api path=/x status=600 latency_ms=10",
            "2026-12-14T09:00:04Z INFO service=api path=/x status=200 latency_ms=-5",
        ]
        for line in malformed_lines:
            with self.subTest(line=line):
                self.assertIsNone(parse_line(line))

    def test_parse_line_boundary_status_values(self) -> None:
        for status in (100, 599):
            line = f"2026-12-14T09:00:04Z INFO service=api path=/x status={status} latency_ms=0"
            entry = parse_line(line)
            self.assertIsNotNone(entry)
            assert entry is not None
            self.assertEqual(entry.status, status)

    def test_parse_line_non_str_raises_type_error(self) -> None:
        with self.assertRaises(TypeError):
            parse_line(None)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            parse_line(123)  # type: ignore[arg-type]

    def test_parse_file_counts_malformed_and_accepts_str_path(self) -> None:
        content = (
            '2026-12-14T09:00:01Z INFO service=api path=/ok status=200 latency_ms=10 msg="ok"\n'
            "BROKEN LINE\n"
            "\n"
            "   \n"
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir) / "app.log"
            tmp_path.write_text(content, encoding="utf-8")

            entries_path, malformed_path = parse_file(tmp_path)
            self.assertEqual(len(entries_path), 1)
            self.assertEqual(malformed_path, 1)

            entries_str, malformed_str = parse_file(str(tmp_path))
            self.assertEqual(entries_str, entries_path)
            self.assertEqual(malformed_str, 1)

    def test_parse_file_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir) / "empty.log"
            tmp_path.write_text("", encoding="utf-8")
            entries, malformed = parse_file(tmp_path)
            self.assertEqual(entries, [])
            self.assertEqual(malformed, 0)

    def test_parse_file_missing_and_directory_and_invalid_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = Path(tmp_dir) / "does_not_exist.log"
            with self.assertRaises(FileNotFoundError):
                parse_file(missing)
            with self.assertRaises(IsADirectoryError):
                parse_file(tmp_dir)

        with self.assertRaises(TypeError):
            parse_file(None)  # type: ignore[arg-type]

    def test_parse_file_invalid_utf8_encoding_handling(self) -> None:
        raw_bytes = (
            b'2026-12-14T09:00:01Z INFO service=api path=/ok status=200 latency_ms=10 msg="\xff\xfe"\n'
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir) / "bad_utf8.log"
            tmp_path.write_bytes(raw_bytes)

            with self.assertRaises(UnicodeDecodeError):
                parse_file(tmp_path)

            entries, malformed = parse_file(tmp_path, errors="replace")
            self.assertEqual(len(entries), 1)
            self.assertEqual(malformed, 0)
            self.assertIn("\ufffd", entries[0].msg)


class TestAnalyzer(unittest.TestCase):
    """Unit tests for ``logpulse.analyzer``."""

    def test_analyze_entries_computes_metrics(self) -> None:
        entries = [
            LogEntry("t1", "INFO", "api", "/ok", 200, 50, "u1", "ok"),
            LogEntry("t2", "ERROR", "order", "/buy", 500, 2100, "u2", "db error"),
        ]
        report = analyze_entries(entries, malformed_lines=1, slow_threshold_ms=1000)
        self.assertIsInstance(report, AnalysisReport)
        self.assertEqual(report.total_entries, 2)
        self.assertEqual(report.malformed_lines, 1)
        self.assertEqual(report.level_counts, {"INFO": 1, "ERROR": 1})
        self.assertEqual(report.error_rate_pct, 50.0)
        self.assertEqual(report.avg_latency_ms, 1075.0)
        self.assertEqual(report.p95_latency_ms, 2100.0)
        self.assertEqual(report.service_errors, {"order": 1})
        self.assertEqual(len(report.slow_requests), 1)
        slow: SlowRequest = report.slow_requests[0]
        self.assertEqual(slow["service"], "order")
        self.assertEqual(slow["latency_ms"], 2100)
        summary = format_summary(report)
        self.assertIn("LogPulse Analysis Summary", summary)
        self.assertIn("SLOW order /buy (2100 ms, status=500)", summary)
        self.assertIn("Critical errors:", summary)

    def test_analyze_entries_empty_sequence(self) -> None:
        for empty_entries in ([], ()):
            with self.subTest(container=type(empty_entries).__name__):
                report = analyze_entries(empty_entries, malformed_lines=2)
                self.assertEqual(report.total_entries, 0)
                self.assertEqual(report.malformed_lines, 2)
                self.assertEqual(report.level_counts, {})
                self.assertEqual(report.service_errors, {})
                self.assertEqual(report.error_rate_pct, 0.0)
                self.assertEqual(report.avg_latency_ms, 0.0)
                self.assertEqual(report.p95_latency_ms, 0.0)
                self.assertEqual(report.slow_requests, [])
                self.assertEqual(report.critical_messages, [])

    def test_analyze_entries_slow_threshold_boundary(self) -> None:
        entries = (
            LogEntry("t1", "INFO", "api", "/fast", 200, 999, "u1", "ok"),
            LogEntry("t2", "INFO", "api", "/exact", 200, 1000, "u1", "edge"),
            LogEntry("t3", "INFO", "api", "/zero", 200, 0, "u1", "instant"),
        )
        report_1000 = analyze_entries(entries, slow_threshold_ms=1000)
        self.assertEqual([item["path"] for item in report_1000.slow_requests], ["/exact"])

        report_zero = analyze_entries(entries, slow_threshold_ms=0)
        self.assertEqual(len(report_zero.slow_requests), 3)

    def test_analyze_entries_error_classification_and_level_normalization(self) -> None:
        entries = [
            LogEntry("t1", "info", "gateway", "/proxy", 503, 120, "u1", "upstream down"),
            LogEntry("t2", "error", "auth", "/login", 403, 30, "u2", "locked"),
        ]
        report = analyze_entries(entries)
        self.assertEqual(report.level_counts, {"INFO": 1, "ERROR": 1})
        self.assertEqual(report.service_errors, {"gateway": 1, "auth": 1})
        self.assertEqual(report.error_rate_pct, 100.0)
        self.assertEqual(len(report.critical_messages), 2)

    def test_percentile_valid_and_invalid_inputs(self) -> None:
        self.assertEqual(_percentile([], 95.0), 0.0)
        self.assertEqual(_percentile([42], 95.0), 42.0)
        values = [10, 20, 30, 40, 50]
        self.assertEqual(_percentile(values, 0.0), 10.0)
        self.assertEqual(_percentile(values, 50.0), 30.0)
        self.assertEqual(_percentile(values, 100.0), 50.0)

        for bad_pct in (-0.1, 100.1):
            with self.assertRaises(ValueError):
                _percentile(values, bad_pct)
        for bad_type in (True, "95"):
            with self.assertRaises(TypeError):
                _percentile(values, bad_type)  # type: ignore[arg-type]

    def test_analyze_entries_validation_errors(self) -> None:
        valid_entry = LogEntry("t1", "INFO", "api", "/ok", 200, 10, "u1", "ok")

        with self.assertRaises(ValueError):
            analyze_entries([valid_entry], malformed_lines=-1)
        with self.assertRaises(ValueError):
            analyze_entries([valid_entry], slow_threshold_ms=-10)
        with self.assertRaises(TypeError):
            analyze_entries([valid_entry], malformed_lines=True)
        with self.assertRaises(TypeError):
            analyze_entries([valid_entry], slow_threshold_ms=False)
        with self.assertRaises(TypeError):
            analyze_entries("not-a-sequence")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            analyze_entries(None)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            analyze_entries([valid_entry, "bad-item"])  # type: ignore[list-item]

        negative_latency = LogEntry("t1", "INFO", "api", "/ok", 200, -1, "u1", "bad")
        with self.assertRaises(ValueError):
            analyze_entries([negative_latency])

    def test_report_to_dict_is_json_serializable(self) -> None:
        entries = [LogEntry("t1", "ERROR", "api", "/err", 500, 1500, "u1", "boom")]
        report = analyze_entries(entries, malformed_lines=1, slow_threshold_ms=1000)
        payload = report.to_dict()
        encoded = json.dumps(payload, ensure_ascii=False)
        decoded = json.loads(encoded)
        self.assertEqual(decoded["total_entries"], 1)
        self.assertEqual(decoded["malformed_lines"], 1)
        self.assertEqual(decoded["slow_requests"][0]["path"], "/err")

    def test_format_summary_without_errors_and_type_check(self) -> None:
        report = analyze_entries(
            [LogEntry("t1", "INFO", "api", "/ok", 200, 15, "u1", "ok")],
            slow_threshold_ms=1000,
        )
        summary = format_summary(report)
        self.assertIn("Total valid entries : 1", summary)
        self.assertNotIn("Critical errors:", summary)
        self.assertNotIn("  - SLOW ", summary)

        with self.assertRaises(TypeError):
            format_summary({"total_entries": 1})  # type: ignore[arg-type]

    def test_mask_sensitive_text_bearer_tokens(self) -> None:
        cases = [
            (
                "invalid token Bearer sk-live-9988776655",
                "invalid token Bearer [REDACTED]",
            ),
            (
                "Authorization: bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.sig_1-2",
                "Authorization: Bearer [REDACTED]",
            ),
            (
                "header=BEARER dG9rZW4rMTIz/==",
                "header=Bearer [REDACTED]",
            ),
            (
                'failed (Bearer tok_abc.123), msg="Bearer xyz-789."',
                'failed (Bearer [REDACTED]), msg="Bearer [REDACTED]."',
            ),
            (
                "Bearer\nnext_line_value",
                "Bearer\nnext_line_value",
            ),
            (
                "NonBearer tok123 my_bearer tok456",
                "NonBearer tok123 my_bearer tok456",
            ),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(mask_sensitive_text(raw), expected)

    def test_mask_sensitive_text_emails(self) -> None:
        cases = [
            ("user=alice@example.com", "user=[REDACTED_EMAIL]"),
            (
                "contact first.last+tag@sub-1.example.co.kr.",
                "contact [REDACTED_EMAIL].",
            ),
            (
                "사용자alice@example.com의 요청 (bob@company.io)",
                "사용자[REDACTED_EMAIL]의 요청 ([REDACTED_EMAIL])",
            ),
            ("path=/v1/users/@me host@localhost", "path=/v1/users/@me host@localhost"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(mask_sensitive_text(raw), expected)

    def test_mask_sensitive_text_combined_and_idempotent(self) -> None:
        raw = (
            "user=alice@example.com auth failed with Bearer sk-live-9988776655; "
            "fallback bob@corp.io used bearer eyJ.abc.xyz"
        )
        expected = (
            "user=[REDACTED_EMAIL] auth failed with Bearer [REDACTED]; "
            "fallback [REDACTED_EMAIL] used Bearer [REDACTED]"
        )
        once = mask_sensitive_text(raw)
        self.assertEqual(once, expected)
        self.assertEqual(mask_sensitive_text(once), expected)

    def test_mask_sensitive_text_edge_and_invalid_inputs(self) -> None:
        self.assertEqual(mask_sensitive_text(""), "")
        self.assertEqual(mask_sensitive_text(None), "")  # type: ignore[arg-type]
        self.assertEqual(mask_sensitive_text("   "), "   ")
        self.assertEqual(mask_sensitive_text("plain log message"), "plain log message")

        for bad_input in (123, ["Bearer secret"], {"msg": "alice@example.com"}):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(TypeError):
                    mask_sensitive_text(bad_input)  # type: ignore[arg-type]

    def test_analyze_and_format_summary_mask_sensitive_data(self) -> None:
        entries = [
            LogEntry(
                "2026-12-14T09:00:15Z",
                "ERROR",
                "auth-api",
                "/v1/users/alice@example.com",
                500,
                1500,
                "alice@example.com",
                "invalid token Bearer sk-live-9988776655 for alice@example.com",
            )
        ]
        report = analyze_entries(entries, slow_threshold_ms=1000)
        summary = format_summary(report)

        self.assertEqual(report.slow_requests[0]["path"], "/v1/users/[REDACTED_EMAIL]")
        self.assertEqual(
            report.critical_messages[0],
            "[2026-12-14T09:00:15Z] auth-api /v1/users/*** status=500: invalid token Bearer *** for ***",
        )
        self.assertIn("Bearer ***", report.critical_messages[0])
        self.assertIn("/v1/users/***", report.critical_messages[0])
        self.assertNotIn("sk-live-9988776655", report.critical_messages[0])
        self.assertNotIn("alice@example.com", report.critical_messages[0])
        self.assertIn(f"  * {report.critical_messages[0]}", summary)
        self.assertNotIn("sk-live-9988776655", summary)
        self.assertNotIn("alice@example.com", summary)

        raw_report = AnalysisReport(
            total_entries=1,
            malformed_lines=0,
            level_counts={"ERROR": 1},
            service_errors={"auth-api": 1},
            error_rate_pct=100.0,
            avg_latency_ms=1500.0,
            p95_latency_ms=1500.0,
            slow_requests=[
                {
                    "timestamp": "t1",
                    "service": "auth-api",
                    "path": "/users/bob@example.com",
                    "latency_ms": 1500,
                    "status": 500,
                }
            ],
            critical_messages=["Bearer secret-123 from bob@example.com"],
        )
        raw_summary = format_summary(raw_report)
        self.assertNotIn("secret-123", raw_summary)
        self.assertNotIn("bob@example.com", raw_summary)
        self.assertIn("Bearer [REDACTED]", raw_summary)
        self.assertIn("[REDACTED_EMAIL]", raw_summary)

    def test_mask_critical_message_tokens_emails_and_edge_cases(self) -> None:
        cases = [
            (
                "invalid token Bearer sk-live-9988776655",
                "invalid token Bearer ***",
            ),
            (
                "Authorization: bearer eyJhbGciOiJIUzI1NiJ9.payload.sig_1-2",
                "Authorization: Bearer ***",
            ),
            (
                "header=BEARER dG9rZW4rMTIz/==",
                "header=Bearer ***",
            ),
            (
                "api_key=sk-live-9988776655 backup=(sk-proj-abc_123-XYZ) upper=SK-test-42.",
                "api_key=*** backup=(***) upper=***.",
            ),
            (
                "user=alice@example.com admin=sk-admin@example.com contact first.last+tag@sub.example.co.kr.",
                "user=*** admin=*** contact ***.",
            ),
            (
                "task-123 disk-01 my_sk-123 NonBearer tok123 /v1/users/@me",
                "task-123 disk-01 my_sk-123 NonBearer tok123 /v1/users/@me",
            ),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                masked = mask_critical_message(raw)
                self.assertEqual(masked, expected)
                self.assertEqual(mask_critical_message(masked), expected)
                self.assertEqual(mask_sensitive_text(masked), expected)

        self.assertEqual(mask_critical_message(""), "")
        self.assertEqual(mask_critical_message(None), "")  # type: ignore[arg-type]
        for bad_input in (123, ["sk-live-1"], {"msg": "alice@example.com"}):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(TypeError):
                    mask_critical_message(bad_input)  # type: ignore[arg-type]

    def test_analyze_entries_critical_messages_mask_all_fields_and_summary_idempotent(self) -> None:
        entries = [
            LogEntry(
                "2026-12-14T09:00:15Z/alice@example.com",
                "ERROR",
                "auth-sk-svc-1234",
                "/v1/tokens/sk-live-11112222/owner/bob@corp.io",
                500,
                320,
                "bob@corp.io",
                "failed Bearer sk-live-9988776655 fallback Bearer jwt.tok_abc-1 key=sk-proj-778899 user=carol@example.com",
            ),
            LogEntry(
                "Bearer ts-secret-001",
                "ERROR",
                "sk-service-5555",
                "/v1/auth/Bearer%20unused",
                503,
                150,
                "dave@example.com",
                "leak Bearer secretToken123 and standalone sk-ant-api03-secret_99 for dave@example.com",
            ),
        ]
        report = analyze_entries(entries, slow_threshold_ms=1000)
        summary = format_summary(report)

        self.assertEqual(len(report.critical_messages), 2)
        self.assertEqual(
            report.critical_messages[0],
            "[2026-12-14T09:00:15Z/***] auth-sk-svc-1234 /v1/tokens/***/owner/*** status=500: "
            "failed Bearer *** fallback Bearer *** key=*** user=***",
        )
        self.assertEqual(
            report.critical_messages[1],
            "[Bearer ***] *** /v1/auth/Bearer%20unused status=503: "
            "leak Bearer *** and standalone *** for ***",
        )

        critical_section = summary.split("Critical errors:\n", maxsplit=1)[1]
        leaked_secrets = (
            "alice@example.com",
            "bob@corp.io",
            "carol@example.com",
            "dave@example.com",
            "ts-secret-001",
            "sk-live-11112222",
            "sk-live-9988776655",
            "jwt.tok_abc-1",
            "sk-proj-778899",
            "sk-service-5555",
            "secretToken123",
            "sk-ant-api03-secret_99",
        )
        for secret in leaked_secrets:
            with self.subTest(secret=secret):
                for critical_msg in report.critical_messages:
                    self.assertNotIn(secret, critical_msg)
                self.assertNotIn(secret, critical_section)

        for critical_msg in report.critical_messages:
            self.assertIn(f"  * {critical_msg}", critical_section)
        self.assertNotIn("[REDACTED]", critical_section)
        self.assertNotIn("[REDACTED_EMAIL]", critical_section)


class TestIntegration(unittest.TestCase):
    """End-to-end tests against the bundled sample log file."""

    def test_sample_log_end_to_end(self) -> None:
        entries, malformed = parse_file(_SAMPLE_LOG_PATH)
        report = analyze_entries(entries, malformed_lines=malformed, slow_threshold_ms=1000)

        self.assertEqual(report.total_entries, 21)
        self.assertEqual(report.malformed_lines, 1)
        self.assertEqual(report.level_counts, {"INFO": 9, "WARN": 6, "ERROR": 6})
        self.assertEqual(
            report.service_errors,
            {"auth-api": 1, "order-api": 3, "payment-api": 2},
        )
        self.assertEqual(report.error_rate_pct, 28.57)
        self.assertEqual(report.avg_latency_ms, 794.67)
        self.assertEqual(report.p95_latency_ms, 3100.0)
        self.assertEqual(len(report.slow_requests), 6)
        self.assertEqual(len(report.critical_messages), 6)

        summary = format_summary(report)
        self.assertIn("Error rate          : 28.57%", summary)
        self.assertIn("Latency (avg / p95) : 794.67 ms / 3100.0 ms", summary)


if __name__ == "__main__":
    unittest.main()
