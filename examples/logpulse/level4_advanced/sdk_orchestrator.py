#!/usr/bin/env python3
"""Antigravity Python SDK (`google-antigravity`) Production Orchestrator Example.

Demonstrates how to embed Antigravity into an external Python application or CI/CD
pipeline using `Agent`, `LocalAgentConfig`, `CapabilitiesConfig`, and real-time
streaming of `tokens`, `response.thoughts`, and `response.tool_calls`.

Usage:
  # 1) Simulation mode (works without google-antigravity installed):
  python3 level4_advanced/sdk_orchestrator.py --dry-run sample_logs/app_sample.log

  # 2) Live Antigravity SDK mode (requires `pip install google-antigravity`):
  python3 level4_advanced/sdk_orchestrator.py sample_logs/app_sample.log
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys
from typing import Any, Dict

# Allow importing local logpulse package without pip install -e
LOGPULSE_SRC = Path(__file__).resolve().parents[1] / "src"
if str(LOGPULSE_SRC) not in sys.path:
    sys.path.insert(0, str(LOGPULSE_SRC))

from logpulse.analyzer import analyze_entries, format_summary  # noqa: E402
from logpulse.parser import parse_file  # noqa: E402


def build_triage_prompt(log_path: Path, summary_text: str, report_dict: Dict[str, Any]) -> str:
    """Build a compact, structured prompt from pre-computed LogPulse metrics."""
    compact_payload = {
        "file": str(log_path),
        "total_entries": report_dict["total_entries"],
        "malformed_lines": report_dict["malformed_lines"],
        "error_rate_pct": report_dict["error_rate_pct"],
        "p95_latency_ms": report_dict["p95_latency_ms"],
        "service_errors": report_dict["service_errors"],
        "slow_requests_count": len(report_dict["slow_requests"]),
    }
    return (
        "당신은 SRE 장애 대응 오케스트레이터입니다. 아래 정량 분석 요약과 지표를 바탕으로\n"
        "1) 가장 시급한 장애 서비스와 근본 원인 가설,\n"
        "2) 즉시 실행할 완화 조치(Mitigation) 3가지를 한국어 마크다운으로 작성하세요.\n\n"
        f"### Metrics JSON\n```json\n{json.dumps(compact_payload, indent=2, ensure_ascii=False)}\n```\n\n"
        f"### Summary\n```\n{summary_text}\n```\n"
    )


async def run_dry_simulation(prompt: str) -> None:
    """Simulate the Antigravity SDK streaming lifecycle without external API calls."""
    print("[DRY-RUN] Initializing LocalAgentConfig (read-only safety mode)...")
    await asyncio.sleep(0.05)

    simulated_thoughts = [
        "Analyzing LogPulse metrics: error_rate > 20%, p95 latency spike detected.",
        "Correlating order-api and payment-api 500/502/504 errors around 09:02Z.",
        "Checking for auth-api 401/403 brute-force sequence and malformed log lines.",
    ]
    for thought in simulated_thoughts:
        print(f"[Thinking] {thought}")
        await asyncio.sleep(0.03)

    simulated_tool_calls = [
        ("read_file", {"Path": "sample_logs/app_sample.log", "StartLine": 1, "EndLine": 30}),
    ]
    for name, args in simulated_tool_calls:
        print(f"[Executing Tool] {name} with args: {args}")
        await asyncio.sleep(0.03)

    simulated_response = (
        "\n--- [Agent Final Report] ---\n"
        "1. 긴급 장애 서비스: `order-api` 및 `payment-api` (09:02Z 구간 DB 커넥션 풀 고갈 및 게이트웨이 타임아웃)\n"
        "2. 보안 경보: `auth-api` `/v1/login` 연속 401/403 발생 및 평문 Bearer 토큰 로그 노출 확인\n"
        "3. 즉시 조치 권고:\n"
        "   - DB 커넥션 풀 상한 및 statement_timeout 점검\n"
        "   - 로그인 엔드포인트 Rate Limiting 강화\n"
        "   - 로그 파이프라인 내 Bearer 토큰 마스킹 필터 즉시 배포\n"
    )
    for chunk in simulated_response.splitlines(keepends=True):
        sys.stdout.write(chunk)
        sys.stdout.flush()
        await asyncio.sleep(0.02)


async def run_live_sdk(prompt: str, allow_write: bool = False) -> None:
    """Execute the real `google-antigravity` Python SDK agent pipeline."""
    try:
        from google.antigravity import Agent, CapabilitiesConfig, LocalAgentConfig
    except ImportError as exc:
        raise RuntimeError(
            "google-antigravity 패키지가 설치되어 있지 않습니다. "
            "`pip install google-antigravity`로 설치하거나 `--dry-run` 모드를 사용하세요."
        ) from exc

    # By default, omit write capabilities for read-only safety; enable only when needed.
    config_kwargs: Dict[str, Any] = {
        "system_instructions": (
            "You are an expert SRE and Python observability assistant. "
            "Provide concise, evidence-based incident diagnostics in Korean."
        )
    }
    if allow_write:
        config_kwargs["capabilities"] = CapabilitiesConfig()

    config = LocalAgentConfig(**config_kwargs)

    async with Agent(config) as agent:
        response = await agent.chat(prompt)

        async def _consume_thoughts() -> None:
            async for thought in response.thoughts:
                print(f"[Thinking] {thought}")

        async def _consume_tools() -> None:
            async for call in response.tool_calls:
                print(f"[Executing Tool] {call.name} with args: {call.args}")

        thought_task = asyncio.create_task(_consume_thoughts())
        tool_task = asyncio.create_task(_consume_tools())

        async for token in response:
            sys.stdout.write(token)
            sys.stdout.flush()
        print()

        await asyncio.gather(thought_task, tool_task, return_exceptions=True)


async def async_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LogPulse Antigravity SDK Orchestrator")
    parser.add_argument("logfile", help="Path to log file")
    parser.add_argument("--slow-ms", type=int, default=1000, help="Slow threshold in ms")
    parser.add_argument("--dry-run", action="store_true", help="Run local simulation without SDK binary")
    parser.add_argument("--allow-write", action="store_true", help="Enable CapabilitiesConfig() write tools")
    args = parser.parse_args(argv)

    log_path = Path(args.logfile)
    if not log_path.exists():
        print(f"Error: file not found: {log_path}", file=sys.stderr)
        return 1

    entries, malformed = parse_file(log_path)
    report = analyze_entries(entries, malformed_lines=malformed, slow_threshold_ms=args.slow_ms)
    summary_text = format_summary(report)
    prompt = build_triage_prompt(log_path, summary_text, report.to_dict())

    if args.dry_run:
        await run_dry_simulation(prompt)
    else:
        await run_live_sdk(prompt, allow_write=args.allow_write)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(async_main()))
