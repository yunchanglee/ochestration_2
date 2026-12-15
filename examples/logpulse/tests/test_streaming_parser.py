"""Unit tests for the streaming log parser ``iter_parse_file``."""

from __future__ import annotations

from collections.abc import Iterator
import inspect
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import logpulse
from logpulse import LogEntry, iter_parse_file, parse_file
from logpulse import parser as parser_module

_SAMPLE_LOG_PATH = (
    Path(__file__).resolve().parent.parent / "sample_logs" / "app_sample.log"
)


class _DummyPathLike:
    """Minimal ``os.PathLike`` wrapper for testing path protocol support."""

    def __init__(self, target: Path) -> None:
        self._target = target

    def __fspath__(self) -> str:
        return str(self._target)


class TestStreamingParser(unittest.TestCase):
    """Unit tests for ``logpulse.iter_parse_file``."""

    def test_exported_from_package(self) -> None:
        self.assertIn("iter_parse_file", logpulse.__all__)
        self.assertIs(logpulse.iter_parse_file, parser_module.iter_parse_file)

    def test_returns_generator_and_streams_lazily(self) -> None:
        lines = [
            f'2026-12-14T09:00:{idx:02d}Z INFO service=api path=/item/{idx} status=200 latency_ms={idx} msg="ok"\n'
            for idx in range(25)
        ]
        lines.insert(1, "MALFORMED LINE TWO\n")
        malformed_calls: list[tuple[int, str]] = []

        with tempfile.TemporaryDirectory() as tmp_dir:
            log_path = Path(tmp_dir) / "stream.log"
            log_path.write_text("".join(lines), encoding="utf-8")

            with mock.patch.object(
                parser_module, "parse_line", wraps=parser_module.parse_line
            ) as parse_spy:
                stream = iter_parse_file(
                    log_path,
                    on_malformed=lambda line_no, raw: malformed_calls.append(
                        (line_no, raw)
                    ),
                )
                self.assertIsInstance(stream, Iterator)
                self.assertTrue(inspect.isgenerator(stream))
                self.assertEqual(parse_spy.call_count, 0)
                self.assertEqual(malformed_calls, [])

                first = next(stream)
                self.assertIsInstance(first, LogEntry)
                self.assertEqual(first.path, "/item/0")
                self.assertEqual(parse_spy.call_count, 1)
                self.assertEqual(malformed_calls, [])

                second = next(stream)
                self.assertEqual(second.path, "/item/1")
                self.assertEqual(parse_spy.call_count, 3)
                self.assertEqual(malformed_calls, [(2, "MALFORMED LINE TWO")])
                stream.close()

    def test_streams_valid_lines_skips_blanks_and_reports_malformed(self) -> None:
        content = (
            '2026-12-14T09:00:01Z INFO service=auth path=/login status=200 latency_ms=12 msg="ok"\n'
            "\n"
            "   \t  \n"
            "BROKEN LINE ONE\n"
            '2026-12-14T09:00:02Z ERROR service=order path=/buy status=500 latency_ms=900 msg="fail"\n'
            "2026-12-14T09:00:03Z INFO service=api path=/x status=999 latency_ms=5\n"
        )
        malformed_events: list[tuple[int, str]] = []

        with tempfile.TemporaryDirectory() as tmp_dir:
            log_path = Path(tmp_dir) / "mixed.log"
            log_path.write_text(content, encoding="utf-8")

            entries = list(
                iter_parse_file(
                    log_path,
                    on_malformed=lambda line_no, raw: malformed_events.append(
                        (line_no, raw)
                    ),
                )
            )
            self.assertEqual(len(entries), 2)
            self.assertEqual([entry.service for entry in entries], ["auth", "order"])
            self.assertEqual(
                malformed_events,
                [
                    (4, "BROKEN LINE ONE"),
                    (
                        6,
                        "2026-12-14T09:00:03Z INFO service=api path=/x status=999 latency_ms=5",
                    ),
                ],
            )

            entries_without_callback = list(iter_parse_file(log_path))
            self.assertEqual(entries_without_callback, entries)

    def test_empty_and_whitespace_only_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            for name, content in (
                ("empty.log", ""),
                ("whitespace.log", "\n   \n\t\r\n  "),
            ):
                with self.subTest(file=name):
                    log_path = Path(tmp_dir) / name
                    log_path.write_text(content, encoding="utf-8")
                    malformed: list[tuple[int, str]] = []

                    entries = list(
                        iter_parse_file(
                            log_path,
                            on_malformed=lambda line_no, raw: malformed.append(
                                (line_no, raw)
                            ),
                        )
                    )
                    self.assertEqual(entries, [])
                    self.assertEqual(malformed, [])

    def test_accepts_str_path_and_pathlike_arguments(self) -> None:
        line = '2026-12-14T09:00:01Z INFO service=api path=/ok status=200 latency_ms=10 msg="ok"\n'
        with tempfile.TemporaryDirectory() as tmp_dir:
            log_path = Path(tmp_dir) / "paths.log"
            log_path.write_text(line, encoding="utf-8")

            from_path = list(iter_parse_file(log_path))
            from_str = list(iter_parse_file(str(log_path)))
            from_pathlike = list(iter_parse_file(_DummyPathLike(log_path)))

            self.assertEqual(len(from_path), 1)
            self.assertEqual(from_str, from_path)
            self.assertEqual(from_pathlike, from_path)

    def test_eager_validation_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = Path(tmp_dir) / "missing.log"
            existing = Path(tmp_dir) / "valid.log"
            existing.write_text("", encoding="utf-8")

            with self.assertRaises(FileNotFoundError):
                iter_parse_file(missing)
            with self.assertRaises(IsADirectoryError):
                iter_parse_file(tmp_dir)
            with self.assertRaises(TypeError):
                iter_parse_file(None)  # type: ignore[arg-type]
            with self.assertRaises(TypeError):
                iter_parse_file(123)  # type: ignore[arg-type]
            with self.assertRaises(TypeError):
                iter_parse_file(existing, on_malformed="not-callable")  # type: ignore[arg-type]

    def test_invalid_utf8_strict_vs_replace(self) -> None:
        raw_bytes = (
            b'2026-12-14T09:00:01Z INFO service=api path=/ok status=200 latency_ms=10 msg="\xff\xfe"\n'
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            log_path = Path(tmp_dir) / "bad_utf8.log"
            log_path.write_bytes(raw_bytes)

            strict_stream = iter_parse_file(log_path)
            with self.assertRaises(UnicodeDecodeError):
                list(strict_stream)

            replaced_entries = list(iter_parse_file(log_path, errors="replace"))
            self.assertEqual(len(replaced_entries), 1)
            self.assertIn("\ufffd", replaced_entries[0].msg)

    def test_matches_parse_file_on_sample_log(self) -> None:
        expected_entries, expected_malformed = parse_file(_SAMPLE_LOG_PATH)
        malformed_events: list[tuple[int, str]] = []

        streamed_entries = list(
            iter_parse_file(
                _SAMPLE_LOG_PATH,
                on_malformed=lambda line_no, raw: malformed_events.append(
                    (line_no, raw)
                ),
            )
        )
        self.assertEqual(streamed_entries, expected_entries)
        self.assertEqual(len(malformed_events), expected_malformed)
        self.assertEqual(
            malformed_events,
            [(16, "THIS IS A MALFORMED LOG LINE WITHOUT KEY VALUE PAIRS")],
        )


if __name__ == "__main__":
    unittest.main()
