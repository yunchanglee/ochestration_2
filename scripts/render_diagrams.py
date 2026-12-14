#!/usr/bin/env python3
"""Render 12 high-resolution technical diagrams for the Antigravity Orchestration guide.

Uses local Chromium headless at 2x device scale factor with Korean fonts
(NanumSquare_ac / D2Coding) and trims/pads with Pillow for crisp textbook embedding.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "assets" / "diagrams"
CHROME_BIN = Path("/home/andrew/.cache/ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell")

BASE_CSS = """
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}
html, body {
  width: 1280px;
  background: #ffffff;
  font-family: 'NanumSquare_ac', 'NanumSquareRound', 'Noto Sans CJK KR', 'Malgun Gothic', sans-serif;
  color: #0F172A;
  -webkit-font-smoothing: antialiased;
}
code, pre, .mono {
  font-family: 'D2Coding', 'NanumGothicCoding', monospace;
}
.canvas {
  width: 1280px;
  padding: 28px 34px 26px 34px;
  background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
  border: 1.5px solid #E2E8F0;
  border-radius: 14px;
}
.header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  padding-bottom: 14px;
  margin-bottom: 20px;
  border-bottom: 2px solid #E2E8F0;
}
.badge {
  display: inline-block;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.04em;
  background: #EEF2FF;
  color: #4338CA;
  margin-bottom: 6px;
}
.title {
  font-size: 22px;
  font-weight: 800;
  color: #0F172A;
  line-height: 1.25;
}
.subtitle {
  font-size: 13px;
  color: #475569;
  margin-top: 3px;
}
.tag-right {
  font-size: 11.5px;
  font-weight: 700;
  color: #64748B;
  background: #F1F5F9;
  padding: 5px 11px;
  border-radius: 8px;
  border: 1px solid #E2E8F0;
}
.footer-note {
  margin-top: 16px;
  padding-top: 10px;
  border-top: 1px dashed #CBD5E1;
  display: flex;
  justify-content: space-between;
  font-size: 11.5px;
  color: #64748B;
}
.card {
  background: #FFFFFF;
  border: 1.5px solid #CBD5E1;
  border-radius: 10px;
  padding: 14px 16px;
  box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}
.pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 700;
}
.pill-indigo { background: #EEF2FF; color: #4338CA; }
.pill-cyan { background: #ECFEFF; color: #0E7490; }
.pill-emerald { background: #ECFDF5; color: #047857; }
.pill-amber { background: #FFFBEB; color: #B45309; }
.pill-rose { background: #FFF1F2; color: #BE123C; }
.pill-slate { background: #F1F5F9; color: #334155; }
"""


def wrap_html(badge: str, title: str, subtitle: str, right_tag: str, body_html: str, footer_left: str, extra_css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<style>
{BASE_CSS}
{extra_css}
</style>
</head>
<body>
<div class="canvas" id="canvas">
  <div class="header">
    <div>
      <div class="badge">{badge}</div>
      <div class="title">{title}</div>
      <div class="subtitle">{subtitle}</div>
    </div>
    <div class="tag-right">{right_tag}</div>
  </div>
  {body_html}
  <div class="footer-note">
    <span>{footer_left}</span>
    <span>Antigravity Orchestration 실무 교육 가이드</span>
  </div>
</div>
</body>
</html>
"""


def diag_01() -> tuple[str, int]:
    extra = """
    .grid-2 { display: grid; grid-template-columns: 1.45fr 1fr; gap: 20px; align-items: stretch; }
    .stage-row { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
    .stage-row:last-child { margin-bottom: 0; }
    .stage-lv {
      width: 54px; height: 54px; border-radius: 10px; display: flex; flex-direction: column;
      align-items: center; justify-content: center; font-weight: 800; color: #fff; flex-shrink: 0;
    }
    .stage-box {
      flex: 1; background: #fff; border: 1.5px solid #CBD5E1; border-radius: 10px; padding: 9px 13px;
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
    }
    .stage-title { font-size: 13.5px; font-weight: 800; color: #0F172A; }
    .stage-desc { font-size: 11.5px; color: #475569; margin-top: 2px; line-height: 1.35; }
    .stage-meta { text-align: right; flex-shrink: 0; }
    """
    stages = [
        ("L0", "#64748B", "단발 프롬프팅 (Zero-Shot / Chat)", "단일 입력→단일 출력. 상태·도구·검증 없음", "기초 응답", "pill-slate"),
        ("L1", "#0284C7", "결정론적 체인 & RAG (Prompt Chaining)", "고정된 순차 파이프라인(검색→요약→포맷팅)", "정형 자동화", "pill-cyan"),
        ("L2", "#4F46E5", "단일 에이전트 루프 (ReAct / Tool Use)", "LLM이 도구를 선택·실행하고 관찰하며 반복 해결", "단일 작업", "pill-indigo"),
        ("L3", "#0D9488", "코드 기반 워크플로우 (Workflow & Subagents)", "parallel/pipeline, 스키마 계약, 서브에이전트 컨텍스트 격리", "복합 공정", "pill-emerald"),
        ("L4", "#7C3AED", "자율 멀티에이전트 스웜 (/swarm & A2A)", "공유 메시지 보드, 코디네이터·워커·적대적 검증자 동적 협업", "대규모 병렬", "pill-amber"),
    ]
    rows_html = ""
    for lv, color, stitle, sdesc, smeta, pill_cls in stages:
        rows_html += f"""
        <div class="stage-row">
          <div class="stage-lv" style="background:{color};">
            <span style="font-size:15px;">{lv}</span>
          </div>
          <div class="stage-box">
            <div>
              <div class="stage-title">{stitle}</div>
              <div class="stage-desc">{sdesc}</div>
            </div>
            <div class="stage-meta"><span class="pill {pill_cls}">{smeta}</span></div>
          </div>
        </div>
        """

    svg_chart = """
    <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
      <div style="font-size:13.5px; font-weight:800; color:#0F172A; margin-bottom:6px;">자율성 vs 결정론 2D 포지셔닝</div>
      <svg viewBox="0 0 430 300" width="100%" height="295">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
          </marker>
        </defs>
        <rect x="46" y="18" width="365" height="240" rx="8" fill="#F8FAFC" stroke="#CBD5E1"/>
        <!-- Quadrant lines -->
        <line x1="228" y1="18" x2="228" y2="258" stroke="#CBD5E1" stroke-dasharray="4 4"/>
        <line x1="46" y1="138" x2="411" y2="138" stroke="#CBD5E1" stroke-dasharray="4 4"/>
        <!-- Axes -->
        <line x1="46" y1="258" x2="414" y2="258" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
        <line x1="46" y1="258" x2="46" y2="14" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
        <text x="230" y="285" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">에이전트 자율성 / 작업 복잡도 →</text>
        <text x="16" y="138" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155" transform="rotate(-90 16 138)">실행 제어력 / 예측 가능성 →</text>
        <!-- Optimal band -->
        <path d="M 85 215 Q 230 105 370 50" fill="none" stroke="#E0E7FF" stroke-width="26" stroke-linecap="round"/>
        <text x="260" y="102" font-size="10.5" font-weight="700" fill="#4338CA">실무 최적 균형 영역</text>
        <!-- Points -->
        <circle cx="85" cy="215" r="12" fill="#64748B"/><text x="85" y="219" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">L0</text>
        <text x="102" y="220" font-size="10.5" font-weight="700" fill="#334155">단발 채팅</text>

        <circle cx="145" cy="110" r="12" fill="#0284C7"/><text x="145" y="114" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">L1</text>
        <text x="145" y="92" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0369A1">체인·RAG</text>

        <circle cx="220" cy="165" r="13" fill="#4F46E5"/><text x="220" y="169" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">L2</text>
        <text x="220" y="190" text-anchor="middle" font-size="10.5" font-weight="700" fill="#4338CA">단일 에이전트</text>

        <circle cx="295" cy="72" r="14" fill="#0D9488"/><text x="295" y="76" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">L3</text>
        <text x="295" y="52" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0F766E">코드 워크플로우</text>

        <circle cx="372" cy="118" r="14" fill="#7C3AED"/><text x="372" y="122" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">L4</text>
        <text x="372" y="146" text-anchor="middle" font-size="10.5" font-weight="700" fill="#6D28D9">자율 스웜</text>
      </svg>
      <div style="font-size:11px; color:#475569; background:#F1F5F9; padding:8px 10px; border-radius:6px; line-height:1.4;">
        <strong>핵심 원칙:</strong> 모든 문제에 L4 스웜을 쓰지 않는다. 예측 가능한 반복 공정은 L3 코드 워크플로우로, 탐색적·다학제 병렬 과제는 L4 스웜으로 설계한다.
      </div>
    </div>
    """

    body = f"""
    <div class="grid-2">
      <div>{rows_html}</div>
      {svg_chart}
    </div>
    """
    return wrap_html(
        "CHAPTER 01 · EVOLUTION",
        "AI 오케스트레이션 5단계 진화 로드맵",
        "단발 프롬프트(L0)에서 코드 기반 워크플로우(L3) 및 자율 멀티에이전트 스웜(L4)까지의 구조적 발전",
        "Architecture Evolution",
        body,
        "L0→L4로 갈수록 병렬 처리량과 문제 해결 범위가 확장되며, L3·L4는 제어력과 자율성의 균형이 핵심",
        extra,
    ), 900


def diag_02() -> tuple[str, int]:
    extra = """
    .vs-grid { display: grid; grid-template-columns: 1fr 48px 1fr; gap: 12px; align-items: stretch; }
    .panel { border-radius: 12px; padding: 16px; border: 2px solid; }
    .panel-bad { background: #FFF5F5; border-color: #FECACA; }
    .panel-good { background: #F0FDF4; border-color: #BBF7D0; }
    .panel-hdr { font-size: 15px; font-weight: 800; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
    .ctx-bar { height: 28px; border-radius: 7px; overflow: hidden; display: flex; border: 1px solid #CBD5E1; margin: 10px 0; font-size: 10.5px; font-weight: 700; color: #fff; }
    .ctx-seg { display: flex; align-items: center; justify-content: center; white-space: nowrap; padding: 0 4px; }
    .bullet-list { list-style: none; margin-top: 10px; }
    .bullet-list li { font-size: 12px; line-height: 1.5; margin-bottom: 6px; padding-left: 14px; position: relative; color: #334155; }
    .bullet-list li::before { content: "•"; position: absolute; left: 0; font-weight: 900; }
    .sub-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 10px 0; }
    .sub-card { background: #fff; border: 1.5px solid #86EFAC; border-radius: 8px; padding: 8px; text-align: center; }
    .sub-card-t { font-size: 11.5px; font-weight: 800; color: #065F46; }
    .sub-card-d { font-size: 10.5px; color: #475569; margin-top: 3px; }
    """
    body = """
    <div class="vs-grid">
      <div class="panel panel-bad">
        <div class="panel-hdr" style="color:#991B1B;">
          <span>Before: 단일 에이전트 컨텍스트 포화</span>
          <span class="pill pill-rose">Context Rot 발생</span>
        </div>
        <div style="font-size:12px; color:#7F1D1D;">모든 파일 탐색·에러 로그·테스트 출력·도구 스키마가 단일 창에 누적</div>
        <div class="ctx-bar">
          <div class="ctx-seg" style="width:18%; background:#64748B;">규칙+도구</div>
          <div class="ctx-seg" style="width:30%; background:#EF4444;">방대한 로그/grep</div>
          <div class="ctx-seg" style="width:28%; background:#F97316;">실패 재시도</div>
          <div class="ctx-seg" style="width:24%; background:#DC2626;">충돌된 지시</div>
        </div>
        <div class="card" style="border-color:#FCA5A5; background:#fff; padding:10px 12px;">
          <div style="font-size:12px; font-weight:800; color:#B91C1C; margin-bottom:4px;">주요 실패 증상 (Single-Thread Bottleneck)</div>
          <ul class="bullet-list">
            <li><strong>Context Rot (컨텍스트 부패):</strong> 노이즈 비율 증가로 초기 핵심 규칙 망각</li>
            <li><strong>Tool Confusion (도구 혼란):</strong> 30개 이상 도구가 동시에 노출되어 오선택 급증</li>
            <li><strong>순차 지연 (Sequential Latency):</strong> 파일 10개 리뷰를 직렬로 처리해 시간 폭증</li>
            <li><strong>단일 모델 과금:</strong> 단순 로그 검색까지 최상위 추론 모델(Pro) 토큰 소모</li>
          </ul>
        </div>
      </div>

      <div style="display:flex; align-items:center; justify-content:center; font-size:22px; font-weight:900; color:#4F46E5;">VS</div>

      <div class="panel panel-good">
        <div class="panel-hdr" style="color:#065F46;">
          <span>After: 오케스트레이션 컨텍스트 격리</span>
          <span class="pill pill-emerald">Context Isolation</span>
        </div>
        <div style="font-size:12px; color:#064E3B;">코디네이터는 고수준 계획·통합만 유지, 워커는 격리된 창에서 실행 후 요약만 반환</div>
        <div class="ctx-bar">
          <div class="ctx-seg" style="width:22%; background:#4F46E5;">계획/계약</div>
          <div class="ctx-seg" style="width:38%; background:#10B981;">정제된 워커 요약(JSON)</div>
          <div class="ctx-seg" style="width:40%; background:#E2E8F0; color:#334155;">여유 컨텍스트(40%+)</div>
        </div>
        <div class="sub-cards">
          <div class="sub-card">
            <div class="sub-card-t">보안 감사 워커</div>
            <div class="sub-card-d">Read/Grep 전용<br/>Flash 티어 · 격리창</div>
          </div>
          <div class="sub-card">
            <div class="sub-card-t">성능 분석 워커</div>
            <div class="sub-card-d">프로파일링 전용<br/>Flash 티어 · 격리창</div>
          </div>
          <div class="sub-card">
            <div class="sub-card-t">구현/테스트 워커</div>
            <div class="sub-card-d">Branch Worktree<br/>Write 허용 · 격리창</div>
          </div>
        </div>
        <div class="card" style="border-color:#86EFAC; background:#fff; padding:10px 12px;">
          <ul class="bullet-list" style="margin-top:0;">
            <li><strong>선명한 추론 유지:</strong> 대용량 중간 로그는 서브에이전트 내부에서 폐기, 결론만 전달</li>
            <li><strong>최소 권한 원칙:</strong> 역할별 도구/파일 쓰기 권한 및 모델 티어 정밀 분리</li>
          </ul>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 01 · WHY ORCHESTRATION",
        "단일 에이전트 컨텍스트 포화 vs 오케스트레이션 컨텍스트 격리",
        "멀티에이전트 분리가 단순 병렬화를 넘어 정확도와 비용 효율을 결정하는 이유",
        "Context Engineering",
        body,
        "오케스트레이션의 본질은 '더 많은 에이전트'가 아니라 '깨끗한 컨텍스트와 역할별 권한/모델 최적화'에 있음",
        extra,
    ), 900


def diag_03() -> tuple[str, int]:
    extra = """
    table.cmp { width: 100%; border-collapse: collapse; font-size: 12px; background: #fff; border-radius: 10px; overflow: hidden; border: 1.5px solid #CBD5E1; }
    table.cmp th { background: #0F172A; color: #fff; padding: 10px 10px; text-align: left; font-weight: 800; font-size: 12px; }
    table.cmp td { padding: 9px 10px; border-top: 1px solid #E2E8F0; vertical-align: middle; line-height: 1.35; }
    table.cmp tr:nth-child(even) td { background: #F8FAFC; }
    .score { display: inline-flex; align-items: center; gap: 6px; font-weight: 800; font-size: 11.5px; }
    .bar-bg { width: 54px; height: 8px; background: #E2E8F0; border-radius: 4px; overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 4px; }
    """
    rows = [
        ("Google<br/>Antigravity / ADK", "CLI(agy)·IDE·2.0 App<br/>Python SDK", "Plan-Execute + Subagent<br/>+ run_workflow + /swarm", "Worktree(branch) / share<br/>Append-only Message Board", 95, "#4F46E5", "MCP + A2A 주도<br/>네이티브 Swarm Board"),
        ("Anthropic<br/>Claude Code / SDK", "CLI·IDE·Agent SDK<br/>Managed Agents", "Subagents(.claude/agents)<br/>Agent Teams(실험적)", "파일 락킹(.claude/tasks)<br/>tmux split panes", 90, "#0D9488", "MCP 표준 창시<br/>컨텍스트 격리 탁월"),
        ("OpenAI<br/>Codex / Agents SDK", "Codex CLI/App<br/>Python/TS Agents SDK", "Handoffs(제어권 이관)<br/>Agents as Tools(매니저)", "History Filtering<br/>on_handoff 훅 / Guardrails", 86, "#0284C7", "대화형 라우팅 강점<br/>Responses API 통합"),
        ("Microsoft / GitHub<br/>MS Agent / Copilot", "MS Agent Framework<br/>Copilot Coding Agent", "AutoGen(동적) + SK(결정론)<br/>통합 그래프·스킬", "Azure Foundry 런타임<br/>GitHub PR 비동기 에이전트", 84, "#2563EB", "엔터프라이즈 .NET/Python<br/>GitHub 이슈→PR 자동화"),
        ("오픈소스 / IDE<br/>LangGraph · CrewAI · Cursor", "Python/TS 라이브러리<br/>AI-Native IDE", "LangGraph(상태 그래프)<br/>CrewAI(역할·Flows)", "DB Checkpointing(HITL)<br/>Cursor Worktrees 병렬", 88, "#7C3AED", "모델 중립성(벤더 락인 회피)<br/>세밀한 상태 머신 제어"),
    ]
    trs = ""
    for camp, surf, pat, iso, sc, col, strength in rows:
        trs += f"""
        <tr>
          <td style="font-weight:800; color:#0F172A; width:16%;">{camp}</td>
          <td style="width:16%; color:#334155;">{surf}</td>
          <td style="width:22%; color:#1E293B;">{pat}</td>
          <td style="width:19%; color:#334155;">{iso}</td>
          <td style="width:12%;">
            <div class="score">
              <div class="bar-bg"><div class="bar-fill" style="width:{sc}%; background:{col};"></div></div>
              <span style="color:{col};">{sc}</span>
            </div>
          </td>
          <td style="width:15%; color:#334155;">{strength}</td>
        </tr>
        """
    body = f"""
    <table class="cmp">
      <thead>
        <tr>
          <th>진영 / 플랫폼</th>
          <th>제공 표면 (Surface)</th>
          <th>핵심 오케스트레이션 패턴</th>
          <th>격리 · 상태 관리</th>
          <th>개발자 워크플로우 적합도</th>
          <th>핵심 강점</th>
        </tr>
      </thead>
      <tbody>{trs}</tbody>
    </table>
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:12px; margin-top:14px;">
      <div class="card" style="padding:10px 12px; border-left:4px solid #4F46E5;">
        <div style="font-size:12px; font-weight:800; color:#4338CA;">1. 프로토콜 수렴 (MCP + A2A)</div>
        <div style="font-size:11px; color:#475569; margin-top:3px;">도구 연결은 Anthropic MCP로, 에이전트 간 협업은 Google A2A로 사실상 표준화</div>
      </div>
      <div class="card" style="padding:10px 12px; border-left:4px solid #0D9488;">
        <div style="font-size:12px; font-weight:800; color:#0F766E;">2. 프롬프트 + 코드 하이브리드</div>
        <div style="font-size:11px; color:#475569; margin-top:3px;">순수 자율 대화(AutoGen 초기)에서 코드 제어(run_workflow/LangGraph/Flows)로 수렴</div>
      </div>
      <div class="card" style="padding:10px 12px; border-left:4px solid #7C3AED;">
        <div style="font-size:12px; font-weight:800; color:#6D28D9;">3. 개발자 워크플로우 일체화</div>
        <div style="font-size:11px; color:#475569; margin-top:3px;">CLI·IDE·데스크톱·CI SDK가 단일 격리 Worktree 및 관측 보드와 결합</div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 02 · ECOSYSTEM LANDSCAPE",
        "2026 5대 AI 진영 오케스트레이션 역량 비교 매트릭스",
        "Google · Anthropic · OpenAI · Microsoft/GitHub · 오픈소스(LangGraph/CrewAI/Cursor) 핵심 아키텍처 대조",
        "5-Camp Benchmark",
        body,
        "적합도 지표는 코딩/개발 자동화 기준의 교육용 아키텍처 성숙도 요약이며, 각 플랫폼의 최신 사양은 2장 본문 참조",
        extra,
    ), 900


def diag_04() -> tuple[str, int]:
    extra = """
    .stack { display: flex; flex-direction: column; gap: 11px; }
    .layer { display: grid; grid-template-columns: 185px 1fr; border-radius: 10px; overflow: hidden; border: 1.5px solid #CBD5E1; background: #fff; }
    .layer-lbl { padding: 14px 14px; color: #fff; display: flex; flex-direction: column; justify-content: center; }
    .layer-body { padding: 11px 16px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; align-items: center; }
    .box-item { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 8px 10px; }
    .box-t { font-size: 12px; font-weight: 800; color: #0F172A; }
    .box-d { font-size: 10.5px; color: #475569; margin-top: 2px; line-height: 1.3; }
    """
    body = """
    <div class="stack">
      <div class="layer">
        <div class="layer-lbl" style="background:#1E293B;">
          <div style="font-size:10.5px; opacity:0.8;">LAYER 4 · SURFACE</div>
          <div style="font-size:14.5px; font-weight:800; margin-top:2px;">사용자 · 개발자 접점</div>
        </div>
        <div class="layer-body">
          <div class="box-item"><div class="box-t">CLI (agy / Claude Code)</div><div class="box-d">터미널·파이프라인·헤드리스 CI 연동</div></div>
          <div class="box-item"><div class="box-t">AI IDE (Antigravity / Cursor)</div><div class="box-d">인라인 Diff·사이드바·Plan/Code</div></div>
          <div class="box-item"><div class="box-t">Desktop App (AGY 2.0)</div><div class="box-d">멀티 워크스페이스·Swarm Board</div></div>
          <div class="box-item"><div class="box-t">Python / TS SDK</div><div class="box-d">애플리케이션 내장·웹훅 자동화</div></div>
        </div>
      </div>

      <div class="layer">
        <div class="layer-lbl" style="background:#4F46E5;">
          <div style="font-size:10.5px; opacity:0.85;">LAYER 3 · ORCHESTRATION</div>
          <div style="font-size:14.5px; font-weight:800; margin-top:2px;">오케스트레이션 엔진</div>
        </div>
        <div class="layer-body">
          <div class="box-item"><div class="box-t">Plan-Execute 2-Phase</div><div class="box-d">고추론 계획 ↔ 고속 실행 분리</div></div>
          <div class="box-item"><div class="box-t">Subagents & Handoffs</div><div class="box-d">비동기 위임·컨텍스트 격리·라우팅</div></div>
          <div class="box-item"><div class="box-t">Workflow / State Graph</div><div class="box-d">parallel·pipeline·LangGraph 체크포인트</div></div>
          <div class="box-item"><div class="box-t">Shared Board Swarm</div><div class="box-d">Coordinator + Worker + Verifier</div></div>
        </div>
      </div>

      <div class="layer">
        <div class="layer-lbl" style="background:#0D9488;">
          <div style="font-size:10.5px; opacity:0.85;">LAYER 2 · PROTOCOL</div>
          <div style="font-size:14.5px; font-weight:800; margin-top:2px;">개방형 표준 프로토콜</div>
        </div>
        <div class="layer-body" style="grid-template-columns: 1fr 1fr;">
          <div class="box-item" style="border-color:#99F6E4; background:#F0FDFA;">
            <div class="box-t" style="color:#0F766E;">MCP (Model Context Protocol) — Agent ↔ Tool/Data</div>
            <div class="box-d">파일시스템·DB·GitHub·사내 API를 표준 스키마(Tools, Resources, Prompts)로 연결하는 USB-C 규격</div>
          </div>
          <div class="box-item" style="border-color:#C7D2FE; background:#EEF2FF;">
            <div class="box-t" style="color:#4338CA;">A2A (Agent-to-Agent Protocol) — Agent ↔ Agent</div>
            <div class="box-d">이종 프레임워크(Antigravity ↔ LangGraph ↔ MS Agent) 간 에이전트 카드 탐색·태스크 위임 표준</div>
          </div>
        </div>
      </div>

      <div class="layer">
        <div class="layer-lbl" style="background:#334155;">
          <div style="font-size:10.5px; opacity:0.85;">LAYER 1 · RUNTIME</div>
          <div style="font-size:14.5px; font-weight:800; margin-top:2px;">실행 · 격리 · 거버넌스</div>
        </div>
        <div class="layer-body">
          <div class="box-item"><div class="box-t">Terminal Sandbox</div><div class="box-d">네트워크·파일 접근 경계 격리</div></div>
          <div class="box-item"><div class="box-t">Git Worktree 격리</div><div class="box-d">병렬 워커 충돌 방지 브랜치 클론</div></div>
          <div class="box-item"><div class="box-t">Hooks & Guardrails</div><div class="box-d">Pre/Post 도구 감사·정책 차단</div></div>
          <div class="box-item"><div class="box-t">Model Tier Router</div><div class="box-d">Pro/Inherit/Flash/Flash-Lite 라우팅</div></div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 02 · STANDARD STACK",
        "2026 표준 멀티에이전트 아키텍처 4계층 스택",
        "Surface(접점) – Orchestration(조율) – Protocol(MCP/A2A) – Runtime(격리·보안) 계층 구조",
        "Open Protocol Stack",
        body,
        "벤더에 종속되지 않는 실무 아키텍처를 설계하려면 Layer 2(MCP & A2A)와 Layer 1(Sandbox/Worktree)의 분리가 핵심",
        extra,
    ), 900


def diag_05() -> tuple[str, int]:
    extra = """
    .flow-wrap { display: grid; grid-template-columns: 1.25fr 1fr; gap: 18px; }
    .step-box { background:#fff; border:1.5px solid #CBD5E1; border-radius:10px; padding:11px 14px; position:relative; }
    .arrow-down { text-align:center; font-size:16px; font-weight:900; color:#4F46E5; margin:4px 0; }
    .policy-row { display:flex; justify-content:space-between; align-items:center; padding:8px 10px; border-radius:7px; background:#F8FAFC; border:1px solid #E2E8F0; margin-bottom:7px; font-size:11.5px; }
    """
    body = """
    <div class="flow-wrap">
      <div class="card" style="background:#F8FAFC;">
        <div style="font-size:14px; font-weight:800; color:#1E293B; margin-bottom:10px;">Plan-Execute-Verify 2단계 아키텍처</div>
        <div class="step-box" style="border-left:5px solid #4F46E5;">
          <div style="display:flex; justify-content:space-between;">
            <span style="font-size:13px; font-weight:800; color:#4338CA;">Phase 1. Planning Model (고추론 모델)</span>
            <span class="pill pill-indigo">/plan · Design</span>
          </div>
          <div style="font-size:11.5px; color:#475569; margin-top:4px;">코드베이스 탐색(read/grep) → 아키텍처 가정 확인 → 단계별 실행 계획 &amp; Re-plan 조건 수립</div>
        </div>
        <div class="arrow-down">↓ <span style="font-size:11px; color:#475569;">exit_plan_mode (계획 확정 · 실행 턴 전환)</span></div>
        <div class="step-box" style="border-left:5px solid #0D9488;">
          <div style="display:flex; justify-content:space-between;">
            <span style="font-size:13px; font-weight:800; color:#0F766E;">Phase 2. Execution Model (고속·저비용 실행)</span>
            <span class="pill pill-emerald">ReAct Loop</span>
          </div>
          <div style="font-size:11.5px; color:#475569; margin-top:4px;">
            <strong>Thought → Tool Call</strong>(<span class="mono">edit_file</span>, <span class="mono">run_command</span>) → <strong>Observation</strong> → <span class="mono">update_steps</span> 진행률 보고
          </div>
        </div>
        <div class="arrow-down">↓ <span style="font-size:11px; color:#DC2626;">에스컬레이션 (2회 연속 검증 실패 / 가정 불일치 / [plan review due])</span></div>
        <div class="step-box" style="border-left:5px solid #F59E0B; background:#FFFBEB;">
          <div style="display:flex; justify-content:space-between;">
            <span style="font-size:13px; font-weight:800; color:#B45309;">Hand-back: enter_plan_mode()</span>
            <span class="pill pill-amber">추측 금지 · 재계획</span>
          </div>
          <div style="font-size:11.5px; color:#78350F; margin-top:4px;">무작정 3차 시도를 하지 않고 발견 사실·실패 원인을 Planning Model에 반납해 계획 수정</div>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:12px;">
        <div class="card">
          <div style="font-size:13.5px; font-weight:800; color:#0F172A; margin-bottom:8px;">실행 제어: Tool Execution Policy</div>
          <div class="policy-row"><span><strong class="mono">always-proceed</strong></span><span class="pill pill-rose">자동 실행(위험 주의)</span></div>
          <div class="policy-row"><span><strong class="mono">proceed-in-sandbox</strong></span><span class="pill pill-emerald">샌드박스 내 자동(권장)</span></div>
          <div class="policy-row"><span><strong class="mono">request-review</strong></span><span class="pill pill-amber">명령마다 사용자 승인</span></div>
          <div class="policy-row" style="margin-bottom:0;"><span><strong class="mono">strict</strong></span><span class="pill pill-slate">읽기 중심·엄격 통제</span></div>
        </div>
        <div class="card" style="background:#EEF2FF; border-color:#C7D2FE;">
          <div style="font-size:13px; font-weight:800; color:#3730A3; margin-bottom:5px;">왜 Plan과 Execute를 분리하는가?</div>
          <div style="font-size:11.5px; color:#312E81; line-height:1.48;">
            • <strong>비용·속도 최적화:</strong> 설계는 고성능 추론 모델이 1회 수행하고, 반복 편집·테스트는 빠른 실행 모델이 담당<br/>
            • <strong>드리프트 방지:</strong> 실행 중 예상 밖 장애 시 <span class="mono">enter_plan_mode</span>로 조기 복귀해 잘못된 방향으로 코드가 오염되는 것을 차단
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 03 · LEVEL 1 FOUNDATION",
        "Antigravity 단일 에이전트 루프 & Plan-Execute-Verify 전환 구조",
        "Planning Model과 Execution Model의 2단계 협동, ReAct 도구 루프 및 샌드박스 실행 정책",
        "Level 1 · Core Loop",
        body,
        "실무 팁: 복잡한 리팩토링은 항상 /plan으로 시작해 검증 기준(Verification)을 명시한 뒤 실행으로 전환",
        extra,
    ), 900


def diag_06() -> tuple[str, int]:
    extra = """
    .cust-grid { display: grid; grid-template-columns: 1.15fr 1fr; gap: 18px; }
    .prio-item { display:flex; align-items:center; gap:10px; background:#fff; border:1.5px solid #CBD5E1; border-radius:9px; padding:9px 12px; margin-bottom:8px; }
    .prio-num { width:28px; height:28px; border-radius:50%; background:#4F46E5; color:#fff; font-weight:800; font-size:13px; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
    .axis-card { background:#fff; border:1.5px solid #CBD5E1; border-radius:9px; padding:9px 12px; margin-bottom:8px; }
    """
    body = """
    <div class="cust-grid">
      <div class="card" style="background:#F8FAFC;">
        <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:10px;">로딩 우선순위 (높음 → 낮음, 충돌 시 상위 우선)</div>
        <div class="prio-item" style="border-color:#4F46E5;">
          <div class="prio-num">1</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">Workspace Project (계층적 디렉토리 탐색)</div>
            <div style="font-size:11px; color:#475569;">CWD → Repo Root까지 올라가며 <span class="mono">.agents/</span>, <span class="mono">AGENTS.md</span>, <span class="mono">GEMINI.md</span> 탐색</div>
          </div>
        </div>
        <div class="prio-item">
          <div class="prio-num" style="background:#0284C7;">2</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">Declared Configurations (워크스페이스 명시 등록)</div>
            <div style="font-size:11px; color:#475569;"><span class="mono">skills.json</span>, <span class="mono">plugins.json</span>에 직접 등록된 경로</div>
          </div>
        </div>
        <div class="prio-item">
          <div class="prio-num" style="background:#0D9488;">3</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">Global Discovery (머신 전역 설정)</div>
            <div style="font-size:11px; color:#475569;"><span class="mono">~/.gemini/config/</span> 아래의 개인 공통 스킬·규칙</div>
          </div>
        </div>
        <div class="prio-item">
          <div class="prio-num" style="background:#64748B;">4</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">Built-in Customizations (내장 기본 스킬)</div>
            <div style="font-size:11px; color:#475569;">Antigravity 기본 번들 스킬 (<span class="mono">run-workflow</span>, <span class="mono">antigravity-guide</span> 등)</div>
          </div>
        </div>
        <div class="prio-item" style="margin-bottom:0;">
          <div class="prio-num" style="background:#94A3B8;">5</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">Global Declared Configurations</div>
            <div style="font-size:11px; color:#475569;">전역 JSON 설정 파일에 명시된 공유 구성</div>
          </div>
        </div>
      </div>

      <div>
        <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:10px;">Customizations 5대 축 &amp; Progressive Disclosure</div>
        <div class="axis-card" style="border-left:4px solid #4F46E5;">
          <div style="display:flex; justify-content:space-between;"><strong style="font-size:12.5px;">Rules (GEMINI.md / AGENTS.md / .agents/rules/)</strong><span class="pill pill-indigo">항상/조건부</span></div>
          <div style="font-size:11px; color:#475569; margin-top:3px;">코딩 컨벤션·금지 규칙 강제. <span class="mono">always_on</span> vs <span class="mono">model_decision</span></div>
        </div>
        <div class="axis-card" style="border-left:4px solid #0D9488;">
          <div style="display:flex; justify-content:space-between;"><strong style="font-size:12.5px;">Skills (.agents/skills/&lt;name&gt;/SKILL.md)</strong><span class="pill pill-emerald">점진적 공개</span></div>
          <div style="font-size:11px; color:#475569; margin-top:3px;">초기엔 <strong>이름+설명(YAML)만</strong> 주입 → 작업 일치 시 전체 본문 로드(토큰 절약!)</div>
        </div>
        <div class="axis-card" style="border-left:4px solid #F59E0B;">
          <div style="display:flex; justify-content:space-between;"><strong style="font-size:12.5px;">Hooks (hooks.json)</strong><span class="pill pill-amber">수명주기 이벤트</span></div>
          <div style="font-size:11px; color:#475569; margin-top:3px;">Pre-tool / Post-tool 시점에 자동 린터·비밀번호 검사·감사 스크립트 실행</div>
        </div>
        <div class="axis-card" style="border-left:4px solid #0284C7;">
          <div style="display:flex; justify-content:space-between;"><strong style="font-size:12.5px;">Plugins (plugin.json) &amp; MCP (mcp_config.json)</strong><span class="pill pill-cyan">번들 · 외부도구</span></div>
          <div style="font-size:11px; color:#475569; margin-top:3px;">스킬·규칙·MCP를 팀 단위 패키지로 배포 및 사내 DB/이슈 트래커 연결</div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 03 · CUSTOMIZATION SYSTEM",
        "Antigravity Customizations 5대 축과 로딩 우선순위",
        "Rules · Skills(Progressive Disclosure) · Hooks · Plugins · MCP의 탐색 경로 및 중복 제거(Deduplication)",
        "Progressive Disclosure",
        body,
        "핵심: 모든 지식을 AGENTS.md에 때려 넣지 말고, 절차적 매뉴얼은 SKILL.md로 분리해 Progressive Disclosure로 컨텍스트 절약",
        extra,
    ), 900


def diag_07() -> tuple[str, int]:
    extra = """
    .seq-card { background:#fff; border:1.5px solid #CBD5E1; border-radius:10px; padding:16px; }
    """
    body = """
    <div class="seq-card">
      <svg viewBox="0 0 1180 390" width="100%" height="385">
        <defs>
          <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
          </marker>
          <marker id="arr-indigo" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#4F46E5"/>
          </marker>
          <marker id="arr-emerald" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
          </marker>
        </defs>

        <!-- Lifelines Headers -->
        <rect x="30" y="12" width="180" height="44" rx="8" fill="#0F172A"/>
        <text x="120" y="32" text-anchor="middle" font-size="13" font-weight="800" fill="#fff">Parent Agent</text>
        <text x="120" y="48" text-anchor="middle" font-size="10.5" fill="#94A3B8">메인 오케스트레이터</text>

        <rect x="320" y="12" width="190" height="44" rx="8" fill="#4F46E5"/>
        <text x="415" y="32" text-anchor="middle" font-size="13" font-weight="800" fill="#fff">Subagent A (Security)</text>
        <text x="415" y="48" text-anchor="middle" font-size="10.5" fill="#E0E7FF">model: flash · inherit</text>

        <rect x="630" y="12" width="190" height="44" rx="8" fill="#0D9488"/>
        <text x="725" y="32" text-anchor="middle" font-size="13" font-weight="800" fill="#fff">Subagent B (Refactor)</text>
        <text x="725" y="48" text-anchor="middle" font-size="10.5" fill="#CCFBF1">workspace: branch</text>

        <rect x="940" y="12" width="210" height="44" rx="8" fill="#334155"/>
        <text x="1045" y="32" text-anchor="middle" font-size="13" font-weight="800" fill="#fff">Reactive Wakeup Bus</text>
        <text x="1045" y="48" text-anchor="middle" font-size="10.5" fill="#CBD5E1">비동기 이벤트 알림 시스템</text>

        <!-- Vertical lines -->
        <line x1="120" y1="56" x2="120" y2="375" stroke="#94A3B8" stroke-width="2" stroke-dasharray="5 4"/>
        <line x1="415" y1="56" x2="415" y2="375" stroke="#A5B4FC" stroke-width="2" stroke-dasharray="5 4"/>
        <line x1="725" y1="56" x2="725" y2="375" stroke="#99F6E4" stroke-width="2" stroke-dasharray="5 4"/>
        <line x1="1045" y1="56" x2="1045" y2="375" stroke="#CBD5E1" stroke-width="2" stroke-dasharray="5 4"/>

        <!-- Step 1 -->
        <rect x="135" y="70" width="210" height="26" rx="5" fill="#EEF2FF" stroke="#C7D2FE"/>
        <text x="240" y="87" text-anchor="middle" font-size="11" font-weight="700" fill="#3730A3">1. define_subagent("sec-auditor")</text>

        <!-- Step 2: parallel invoke -->
        <line x1="120" y1="115" x2="408" y2="115" stroke="#4F46E5" stroke-width="2.2" marker-end="url(#arr-indigo)"/>
        <text x="265" y="109" text-anchor="middle" font-size="11" font-weight="800" fill="#4338CA">2a. invoke_subagent(Role="보안 감사")</text>

        <line x1="120" y1="142" x2="718" y2="142" stroke="#059669" stroke-width="2.2" marker-end="url(#arr-emerald)"/>
        <text x="560" y="136" text-anchor="middle" font-size="11" font-weight="800" fill="#047857">2b. invoke_subagent(Workspace="branch")</text>

        <!-- Parallel execution bars -->
        <rect x="407" y="122" width="16" height="105" rx="4" fill="#4F46E5"/>
        <rect x="717" y="148" width="16" height="130" rx="4" fill="#0D9488"/>

        <!-- Step 3: Parent stops polling -->
        <rect x="30" y="168" width="180" height="44" rx="7" fill="#FFFBEB" stroke="#FCD34D"/>
        <text x="120" y="187" text-anchor="middle" font-size="11" font-weight="800" fill="#B45309">3. 대기 상태 (No Polling!)</text>
        <text x="120" y="203" text-anchor="middle" font-size="10" fill="#78350F">턴 종료 · sleep 루프 불필요</text>

        <!-- Step 4: Return A -->
        <line x1="415" y1="224" x2="1038" y2="224" stroke="#4F46E5" stroke-width="2" marker-end="url(#arr-indigo)"/>
        <text x="570" y="218" text-anchor="middle" font-size="10.5" font-weight="700" fill="#4338CA">4a. 완료 메시지 발행 (conversationId)</text>
        <line x1="1038" y1="242" x2="128" y2="242" stroke="#334155" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr)"/>
        <text x="275" y="236" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0F172A">Reactive Wakeup (자동 재개)</text>

        <!-- Step 5: send_message follow-up -->
        <line x1="120" y1="274" x2="408" y2="274" stroke="#4F46E5" stroke-width="2" marker-end="url(#arr-indigo)"/>
        <text x="265" y="268" text-anchor="middle" font-size="10.5" font-weight="700" fill="#4338CA">5. send_message(id, "CWE 기준 추가 확인")</text>

        <!-- Step 6: Return B -->
        <line x1="725" y1="298" x2="1038" y2="298" stroke="#059669" stroke-width="2" marker-end="url(#arr-emerald)"/>
        <text x="880" y="292" text-anchor="middle" font-size="10.5" font-weight="700" fill="#047857">4b. branch 작업 완료 &amp; diff 요약</text>
        <line x1="1038" y1="316" x2="128" y2="316" stroke="#334155" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr)"/>

        <!-- Step 7: Integrate & Kill -->
        <rect x="26" y="330" width="320" height="36" rx="7" fill="#F0FDF4" stroke="#86EFAC"/>
        <text x="186" y="346" text-anchor="middle" font-size="11" font-weight="800" fill="#065F46">6. 결과 통합 후 manage_subagents(Action="kill")</text>
        <text x="186" y="360" text-anchor="middle" font-size="10" fill="#047857">주의: kill 전에 branch/share 편집 내용을 반드시 메인에 병합!</text>
      </svg>
    </div>
    """
    return wrap_html(
        "CHAPTER 04 · LEVEL 2 SUBAGENTS",
        "서브에이전트 비동기 라이프사이클 & Reactive Wakeup 시퀀스",
        "define_subagent → invoke_subagent → send_message 재활용 → manage_subagents 종료의 전체 흐름",
        "Async Delegation",
        body,
        "핵심 규칙: 폴링 루프(sleep)를 절대 돌리지 말 것 — 턴을 마치면 시스템이 완료 메시지를 자동 주입(Reactive Wakeup)",
        extra,
    ), 900


def diag_08() -> tuple[str, int]:
    extra = """
    .top-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 16px; }
    .iso-card { background:#fff; border:1.5px solid #CBD5E1; border-radius:10px; padding:13px 14px; }
    .tier-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
    .tier-card { border-radius:9px; padding:11px 12px; border:1.5px solid; background:#fff; }
    """
    body = """
    <div class="top-3">
      <div class="iso-card" style="border-top:5px solid #64748B;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span class="mono" style="font-size:14px; font-weight:800;">workspace="inherit"</span>
          <span class="pill pill-slate">기본값 · 읽기 최적</span>
        </div>
        <div style="font-size:11.5px; color:#334155; line-height:1.45;">
          • 부모 에이전트와 <strong>동일 디렉토리 공유</strong><br/>
          • 디스크 복제 오버헤드 0<br/>
          • <strong>주의:</strong> 두 워커가 동시에 같은 파일을 수정하면 Race Condition 발생 → <strong>탐색/리뷰 전용</strong> 권장
        </div>
      </div>

      <div class="iso-card" style="border-top:5px solid #0284C7;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span class="mono" style="font-size:14px; font-weight:800;">workspace="share"</span>
          <span class="pill pill-cyan">스토리지 공유 격리</span>
        </div>
        <div style="font-size:11.5px; color:#334155; line-height:1.45;">
          • Repo 스토리지를 공유하는 <strong>격리된 작업 사본</strong><br/>
          • 대용량 리포지토리에서도 빠른 생성<br/>
          • 독립 빌드·테스트 가능하며, 종료/kill 시 격리 작업 공간 자동 삭제됨
        </div>
      </div>

      <div class="iso-card" style="border-top:5px solid #4F46E5;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span class="mono" style="font-size:14px; font-weight:800;">workspace="branch"</span>
          <span class="pill pill-indigo">Git Worktree 완전 격리</span>
        </div>
        <div style="font-size:11.5px; color:#334155; line-height:1.45;">
          • 독립적인 브랜치/클론(Worktree) 생성<br/>
          • 다수 워커가 <strong>동시에 코드 수정·테스트</strong>해도 충돌 0%<br/>
          • <strong>필수:</strong> 패치/커밋을 부모에 병합한 뒤 <span class="mono">kill</span> 호출
        </div>
      </div>
    </div>

    <div class="card" style="background:#F8FAFC;">
      <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:10px;">모델 티어링 (Model Tiering) 비용·지연·품질 라우팅 전략</div>
      <div class="tier-grid">
        <div class="tier-card" style="border-color:#CBD5E1;">
          <div style="display:flex; justify-content:space-between;"><strong class="mono">flash_lite</strong><span class="pill pill-slate">초저비용·초고속</span></div>
          <div style="font-size:11px; color:#475569; margin-top:5px; line-height:1.4;">대량 파일 분류, 단순 포맷 추출, 100+ Fan-out 스캔 작업</div>
        </div>
        <div class="tier-card" style="border-color:#99F6E4;">
          <div style="display:flex; justify-content:space-between;"><strong class="mono">flash</strong><span class="pill pill-emerald">균형형 워커</span></div>
          <div style="font-size:11px; color:#475569; margin-top:5px; line-height:1.4;">단위 테스트 작성, 코드 스타일/보안 정적 점검, 로그 분석</div>
        </div>
        <div class="tier-card" style="border-color:#C7D2FE;">
          <div style="display:flex; justify-content:space-between;"><strong class="mono">inherit</strong><span class="pill pill-indigo">기본 계승</span></div>
          <div style="font-size:11px; color:#475569; margin-top:5px; line-height:1.4;">부모 에이전트와 동일 모델 유지. 일관된 추론 깊이가 필요할 때</div>
        </div>
        <div class="tier-card" style="border-color:#FCD34D; background:#FFFBEB;">
          <div style="display:flex; justify-content:space-between;"><strong class="mono">pro</strong><span class="pill pill-amber">최고 추론력</span></div>
          <div style="font-size:11px; color:#78350F; margin-top:5px; line-height:1.4;">복잡한 아키텍처 설계, 난해한 동시성 버그 근본 원인 분석</div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 04 · ISOLATION & COST",
        "워크스페이스 격리 3모드와 모델 티어링 전략",
        "병렬 파일 충돌을 막는 Git Worktree 격리 선택 기준 및 작업 난이도별 모델 라우팅",
        "Isolation & Routing",
        body,
        "규칙: Read-only 탐색은 inherit+flash, 동시 코드 편집은 branch+inherit/pro, 대량 단순 판별은 flash_lite",
        extra,
    ), 900


def diag_09() -> tuple[str, int]:
    extra = """
    .wf-grid { display: grid; grid-template-columns: 1.5fr 1fr; gap: 18px; align-items: stretch; }
    .code-panel { background:#0F172A; color:#E2E8F0; border-radius:10px; padding:14px 16px; font-size:11.5px; line-height:1.58; white-space:pre-wrap; overflow:hidden; }
    .kw { color:#93C5FD; font-weight:700; }
    .fn { color:#5EEAD4; font-weight:700; }
    .st { color:#FDE68A; }
    .cm { color:#64748B; }
    """
    body = """
    <div class="wf-grid">
      <div class="card" style="padding:12px;">
        <div style="font-size:13.5px; font-weight:800; color:#0F172A; margin-bottom:8px;">run_workflow 실행 흐름 (Fan-out → Schema 검증 → Pipeline)</div>
        <svg viewBox="0 0 700 320" width="100%" height="315">
          <defs>
            <marker id="warr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
            </marker>
          </defs>
          <!-- Phase 1 -->
          <rect x="20" y="20" width="150" height="74" rx="10" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/>
          <text x="95" y="42" text-anchor="middle" font-size="11.5" font-weight="800" fill="#4338CA">phase("Discover")</text>
          <text x="95" y="60" text-anchor="middle" font-size="10.5" fill="#1E293B">대상 파일 목록 추출</text>
          <text x="95" y="77" text-anchor="middle" font-size="10" font-weight="700" fill="#4F46E5">JSON array 반환</text>

          <!-- Arrow to fan-out -->
          <line x1="170" y1="57" x2="225" y2="57" stroke="#475569" stroke-width="2" marker-end="url(#warr)"/>

          <!-- Phase 2 Parallel -->
          <rect x="232" y="10" width="245" height="190" rx="10" fill="#F0FDFA" stroke="#0D9488" stroke-width="2" stroke-dasharray="5 3"/>
          <text x="354" y="30" text-anchor="middle" font-size="11.5" font-weight="800" fill="#0F766E">phase("Review") · parallel(files, fn)</text>

          <rect x="250" y="44" width="208" height="40" rx="7" fill="#fff" stroke="#5EEAD4"/>
          <text x="354" y="61" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Agent 1: parser.py</text>
          <text x="354" y="76" text-anchor="middle" font-size="9.5" fill="#047857">finish(schema) 검증 완료</text>

          <rect x="250" y="94" width="208" height="40" rx="7" fill="#fff" stroke="#5EEAD4"/>
          <text x="354" y="111" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Agent 2: analyzer.py</text>
          <text x="354" y="126" text-anchor="middle" font-size="9.5" fill="#047857">finish(schema) 검증 완료</text>

          <rect x="250" y="144" width="208" height="40" rx="7" fill="#fff" stroke="#5EEAD4"/>
          <text x="354" y="161" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Agent 3: cli.py</text>
          <text x="354" y="176" text-anchor="middle" font-size="9.5" fill="#047857">finish(schema) 검증 완료</text>

          <!-- Arrow to Aggregate -->
          <line x1="477" y1="105" x2="525" y2="105" stroke="#475569" stroke-width="2" marker-end="url(#warr)"/>

          <!-- Phase 3 -->
          <rect x="532" y="55" width="150" height="100" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="2"/>
          <text x="607" y="78" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B45309">phase("Synthesize")</text>
          <text x="607" y="97" text-anchor="middle" font-size="10.5" fill="#1E293B">원본 입력 순서 보장</text>
          <text x="607" y="113" text-anchor="middle" font-size="10.5" fill="#1E293B">최종 리포트 생성</text>
          <text x="607" y="136" text-anchor="middle" font-size="10" font-weight="700" fill="#B45309">log() + print() 출력</text>

          <!-- Warning box -->
          <rect x="20" y="224" width="662" height="82" rx="9" fill="#FFF1F2" stroke="#FDA4AF"/>
          <text x="36" y="247" font-size="11.5" font-weight="800" fill="#BE123C">런타임 핵심 동작 규칙 (Fail-Fast &amp; Contract Enforcement)</text>
          <text x="36" y="267" font-size="10.5" fill="#881337">1. schema는 필수: 에이전트가 finish 도구를 호출하지 않고 종료하면 워크플로우 즉시 실패</text>
          <text x="36" y="284" font-size="10.5" fill="#881337">2. parallel() 중 1개 에이전트가 실패하면 나머지 형제 에이전트도 자동 취소됨 (Fail-Fast)</text>
          <text x="36" y="301" font-size="10.5" fill="#881337">3. 각 에이전트는 스크립트나 형제 에이전트를 보지 못함 → 필요한 모든 맥락을 prompt f-string에 주입</text>
        </svg>
      </div>

      <div class="code-panel mono">
<span class="cm"># workflow_code_review.py (Top-level await)</span>
<span class="fn">phase</span>(<span class="st">"Discover"</span>)
files = <span class="kw">await</span> <span class="fn">agent</span>(
    <span class="st">"src/logpulse 아래 .py 파일 경로 목록만 반환"</span>,
    schema={<span class="st">"type"</span>: <span class="st">"array"</span>, <span class="st">"items"</span>: {<span class="st">"type"</span>: <span class="st">"string"</span>}},
)

<span class="fn">phase</span>(<span class="st">"Review"</span>)
reviews = <span class="kw">await</span> <span class="fn">parallel</span>(
    files,
    <span class="kw">lambda</span> f: <span class="fn">agent</span>(
        <span class="st">f"{f}의 버그와 타입 오류를 점검하라."</span>,
        schema={
            <span class="st">"type"</span>: <span class="st">"object"</span>,
            <span class="st">"properties"</span>: {<span class="st">"issues"</span>: {<span class="st">"type"</span>: <span class="st">"array"</span>}},
        },
        role=<span class="st">f"Review {f}"</span>,
        model=<span class="st">"flash"</span>,
    ),
)
<span class="fn">log</span>(<span class="st">f"총 {len(reviews)}개 파일 리뷰 완료"</span>)
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 05 · LEVEL 3 WORKFLOWS",
        "run_workflow 코드 기반 Fan-out / Pipeline & Schema 계약",
        "Python 제어 흐름(phase, parallel, pipeline)과 JSON Schema 강제 검증으로 재현성 확보",
        "Code Orchestration",
        body,
        "참고: 순차 의존성이 있는 작업은 parallel 대신 pipeline(items, fn)을 사용하여 이전 결과 순서대로 직렬 실행",
        extra,
    ), 900


def diag_10() -> tuple[str, int]:
    extra = """
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .step-pill { display:inline-block; background:#4F46E5; color:#fff; font-size:10.5px; font-weight:800; padding:2px 7px; border-radius:5px; margin-right:6px; }
    """
    body = """
    <div class="two-col">
      <div class="card" style="background:#F8FAFC;">
        <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:10px;">패턴 A. 컨텍스트 유지 에이전트 (Stateful Multi-Turn)</div>
        <div style="font-size:11.5px; color:#475569; margin-bottom:10px;">
          <span class="mono">await agent(...)</span>는 일회성 실행인 반면, <span class="mono">r = agent(...)</span> 후 <span class="mono">await r(...)</span>를 호출하면 동일 대화 컨텍스트를 유지함.
        </div>
        <div class="card" style="margin-bottom:8px; border-left:4px solid #4F46E5;">
          <span class="step-pill">Turn 1</span><strong class="mono" style="font-size:11.5px;">bugs = await reviewer("버그 목록 추출", array_schema)</strong>
          <div style="font-size:11px; color:#475569; margin-top:3px;">리뷰어가 코드를 읽고 결함 리스트를 기억한 상태로 응답</div>
        </div>
        <div class="card" style="margin-bottom:8px; border-left:4px solid #0D9488;">
          <span class="step-pill" style="background:#0D9488;">Parallel</span><strong class="mono" style="font-size:11.5px;">fixes = await parallel(bugs, fix_worker)</strong>
          <div style="font-size:11px; color:#475569; margin-top:3px;">별도 워커들이 각 버그를 병렬 수정</div>
        </div>
        <div class="card" style="margin-bottom:8px; border-left:4px solid #7C3AED;">
          <span class="step-pill" style="background:#7C3AED;">Turn 2</span><strong class="mono" style="font-size:11.5px;">ok = await reviewer("수정 결과 재검증", bool_schema)</strong>
          <div style="font-size:11px; color:#475569; margin-top:3px;">Turn 1의 기준을 그대로 기억하는 동일 리뷰어가 최종 통과 판정</div>
        </div>
        <div style="font-size:11px; color:#64748B;">종료 시 <span class="mono">del reviewer</span>로 명시적 해제 (미호출 시 워크플로우 종료 때 자동 정리)</div>
      </div>

      <div class="card" style="background:#F8FAFC;">
        <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:10px;">패턴 B. trajectory() 마이닝 &amp; schedule() 자동화</div>
        <div class="card" style="margin-bottom:10px; border-left:4px solid #0284C7;">
          <div style="font-size:12.5px; font-weight:800; color:#0369A1;">trajectory(tools=["run_command"], last=20)</div>
          <div style="font-size:11px; color:#475569; margin-top:4px; line-height:1.45;">
            • 워크플로우 시작 전 부모 대화의 과거 스텝(<span class="mono">status=="ERROR"</span>)만 정밀 추출<br/>
            • 실패한 명령 재실행 없이 에러 출력 슬라이스만 디버거 프롬프트에 주입<br/>
            • 메모리에서 비워진(<span class="mono">CLEARED</span>) 스텝은 <span class="mono">transcript_full.jsonl</span> 참조
          </div>
        </div>
        <div class="card" style="border-left:4px solid #F59E0B; background:#FFFBEB;">
          <div style="font-size:12.5px; font-weight:800; color:#B45309;">schedule() — Cron · Timer · Daemon</div>
          <div style="font-size:11px; color:#78350F; margin-top:4px; line-height:1.45;">
            • <strong>CronExpression:</strong> <span class="mono">"0 9 * * 1-5"</span> 평일 오전 로그 헬스체크 (<span class="mono">IsDaemon=True</span>로 상시 유지)<br/>
            • <strong>DurationSeconds + TimerCondition:</strong> 타임아웃 대기 중 서브에이전트 응답 오면 즉시 조기 깨우기(Early Cancel)
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 05 · STATEFUL & AUTOMATION",
        "컨텍스트 유지 멀티턴 에이전트 · trajectory() · schedule() 아키텍처",
        "Evaluator-Optimizer 루프 구현, 과거 실행 이력 마이닝, 크론/타이머 기반 백그라운드 자동화",
        "Stateful + Cron",
        body,
        "주의: 한 에이전트 인스턴스는 await agent(...) 일회용 또는 a(...) 연속 호출 중 한 가지 패턴으로만 사용해야 함",
        extra,
    ), 900


def diag_11() -> tuple[str, int]:
    extra = """
    .sw-wrap { display: grid; grid-template-columns: 1.55fr 1fr; gap: 16px; }
    """
    body = """
    <div class="sw-wrap">
      <div class="card" style="padding:12px;">
        <svg viewBox="0 0 740 330" width="100%" height="325">
          <!-- Board -->
          <rect x="210" y="16" width="320" height="74" rx="12" fill="#0F172A" stroke="#4F46E5" stroke-width="2.5"/>
          <text x="370" y="42" text-anchor="middle" font-size="14" font-weight="800" fill="#fff">Shared Append-Only Message Board</text>
          <text x="370" y="61" text-anchor="middle" font-size="10.5" fill="#94A3B8">@멘션 브리프 · 상태 전이(working/waiting/stopped) · 비용 0 대기</text>
          <text x="370" y="78" text-anchor="middle" font-size="10" font-weight="700" fill="#38BDF8">Swarm Board UI (/swarm board · Alt+S) 실시간 관측</text>

          <!-- Coordinator -->
          <rect x="20" y="132" width="175" height="92" rx="10" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/>
          <text x="107" y="156" text-anchor="middle" font-size="12.5" font-weight="800" fill="#3730A3">Coordinator</text>
          <text x="107" y="174" text-anchor="middle" font-size="10.5" fill="#312E81">고추론 모델 (Pro/Carbon)</text>
          <text x="107" y="191" text-anchor="middle" font-size="10" fill="#475569">• 목표 분해 &amp; swarm add</text>
          <text x="107" y="207" text-anchor="middle" font-size="10" fill="#475569">• 브랜치 병합 &amp; 최종 종합</text>

          <!-- Workers -->
          <rect x="225" y="132" width="290" height="175" rx="10" fill="#F8FAFC" stroke="#0D9488" stroke-width="2" stroke-dasharray="5 3"/>
          <text x="370" y="152" text-anchor="middle" font-size="11.5" font-weight="800" fill="#0F766E">Specialized Workers (병렬 격리)</text>

          <rect x="242" y="164" width="256" height="58" rx="8" fill="#fff" stroke="#5EEAD4"/>
          <text x="370" y="183" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Worker-1 (parser-jsonl) · workspace="share"</text>
          <text x="370" y="200" text-anchor="middle" font-size="10" fill="#475569">독립 작업 복사본에서 JSONL 파서 구현</text>
          <text x="370" y="214" text-anchor="middle" font-size="9.5" fill="#0D9488">완료 후 보드에 결과 보고 → waiting (토큰 0)</text>

          <rect x="242" y="232" width="256" height="58" rx="8" fill="#fff" stroke="#5EEAD4"/>
          <text x="370" y="251" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Worker-2 (alert-rules) · workspace="branch"</text>
          <text x="370" y="268" text-anchor="middle" font-size="10" fill="#475569">독립 브랜치 클론에서 이상 탐지 룰 구현</text>
          <text x="370" y="282" text-anchor="middle" font-size="9.5" fill="#0D9488">tasks=[...] 샤딩으로 수평 확장 가능</text>

          <!-- Adversarial Verifier -->
          <rect x="545" y="132" width="175" height="92" rx="10" fill="#ECFDF5" stroke="#059669" stroke-width="2"/>
          <text x="632" y="156" text-anchor="middle" font-size="12.5" font-weight="800" fill="#065F46">Adversarial Verifier</text>
          <text x="632" y="174" text-anchor="middle" font-size="10.5" fill="#047857">workspace="inherit"</text>
          <text x="632" y="191" text-anchor="middle" font-size="10" fill="#334155">• 엣지 케이스 공격 테스트</text>
          <text x="632" y="207" text-anchor="middle" font-size="10" fill="#334155">• Diff 감사 후 반려/승인</text>

          <!-- Connections -->
          <line x1="107" y1="132" x2="230" y2="85" stroke="#4F46E5" stroke-width="2"/>
          <line x1="370" y1="132" x2="370" y2="90" stroke="#0D9488" stroke-width="2"/>
          <line x1="632" y1="132" x2="510" y2="85" stroke="#059669" stroke-width="2"/>
        </svg>
      </div>

      <div style="display:flex; flex-direction:column; gap:10px;">
        <div class="card">
          <div style="font-size:13px; font-weight:800; color:#0F172A; margin-bottom:6px;">Swarm 핵심 액션 (swarm tool)</div>
          <div style="font-size:11px; color:#334155; line-height:1.55;">
            • <strong class="mono">add</strong>: 워커 생성 + 공개 브리프 게시 (<span class="mono">n</span>/<span class="mono">tasks</span> 샤딩, <span class="mono">fork</span> 지원)<br/>
            • <strong class="mono">status</strong>: 전체 멤버 모델·상태(<span class="mono">working</span>/<span class="mono">waiting</span>/<span class="mono">stopped</span>) 조회<br/>
            • <strong class="mono">model</strong>: 쿼터 소진 시 대화 유지한 채 <span class="mono">waiting</span> 워커 모델 핫스왑<br/>
            • <strong class="mono">kill</strong>: 작업 완료 후 영구 종료 및 <span class="mono">share/branch</span> 폴더 삭제
          </div>
        </div>
        <div class="card" style="background:#FFF1F2; border-color:#FECDD3;">
          <div style="font-size:12.5px; font-weight:800; color:#BE123C; margin-bottom:4px;">절대 수칙: Land First, Kill Later</div>
          <div style="font-size:11px; color:#881337; line-height:1.45;">
            <span class="mono">kill</span>을 호출하면 워커의 격리된 <span class="mono">share</span>/<span class="mono">branch</span> 디렉토리가 영구 삭제된다. 반드시 브랜치를 메인 작업본에 병합(merge)하고 테스트를 통과한 뒤 <span class="mono">kill</span>을 호출해야 한다.
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 06 · LEVEL 4 SWARM",
        "/swarm 멀티 워커 협업 & Shared Message Board 아키텍처",
        "Coordinator · Specialized Workers · Adversarial Verifier 3각 편대와 Zero-Token 대기 메커니즘",
        "Swarm Architecture",
        body,
        "Swarm 모드는 사용자가 /swarm을 명시적으로 호출하거나 이미 활성화된 스웜 세션 내에서만 사용",
        extra,
    ), 900


def diag_12() -> tuple[str, int]:
    extra = """
    .sdk-grid { display: grid; grid-template-columns: 1.25fr 1fr; gap: 18px; }
    .pipe-step { display:flex; align-items:center; gap:10px; background:#fff; border:1.5px solid #CBD5E1; border-radius:9px; padding:10px 13px; margin-bottom:9px; }
    .pipe-ico { width:34px; height:34px; border-radius:8px; display:flex; align-items:center; justify-content:center; font-weight:800; color:#fff; font-size:13px; flex-shrink:0; }
    """
    body = """
    <div class="sdk-grid">
      <div class="card" style="background:#F8FAFC;">
        <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:10px;">Antigravity Python SDK 프로덕션 통합 파이프라인</div>
        <div class="pipe-step" style="border-left:4px solid #64748B;">
          <div class="pipe-ico" style="background:#64748B;">1</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">트리거 (CI/CD · Webhook · Cron 서비스)</div>
            <div style="font-size:11px; color:#475569;">GitHub PR 오픈, 장애 알림 로그 급증, 배치 스케줄 이벤트 수신</div>
          </div>
        </div>
        <div class="pipe-step" style="border-left:4px solid #4F46E5;">
          <div class="pipe-ico" style="background:#4F46E5;">2</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">LocalAgentConfig &amp; CapabilitiesConfig</div>
            <div style="font-size:11px; color:#475569;">시스템 지침·권한 경계 설정 (기본값 Read-Only, 필요 시만 Write 활성화)</div>
          </div>
        </div>
        <div class="pipe-step" style="border-left:4px solid #0D9488;">
          <div class="pipe-ico" style="background:#0D9488;">3</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">async with Agent(config) as agent: 스트리밍 실행</div>
            <div style="font-size:11px; color:#475569;"><span class="mono">response.thoughts</span>(추론) &amp; <span class="mono">response.tool_calls</span>(도구 호출) 실시간 감시·로깅</div>
          </div>
        </div>
        <div class="pipe-step" style="border-left:4px solid #F59E0B; margin-bottom:0;">
          <div class="pipe-ico" style="background:#F59E0B;">4</div>
          <div>
            <div style="font-size:12.5px; font-weight:800;">거버넌스 검증 &amp; 외부 시스템 반영</div>
            <div style="font-size:11px; color:#475569;">Slack/Jira 리포트 발송 또는 승인 게이트(HITL) 통과 후 PR 코멘트 등록</div>
          </div>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:10px;">
        <div class="card">
          <div style="font-size:13.5px; font-weight:800; color:#0F172A; margin-bottom:8px;">프로덕션 운영 거버넌스 4대 통제</div>
          <div style="font-size:11.5px; color:#334155; line-height:1.55;">
            <strong>① 권한 계층 분리:</strong> Global 기본 정책 위에 Project별 <span class="mono">Sandbox</span>·<span class="mono">Internet</span>·<span class="mono">File Access</span> 오버라이드 적용<br/>
            <strong>② 샌드박스 우선:</strong> 네트워크·워크스페이스 외 접근 차단(<span class="mono">BypassSandbox=false</span> 기본)<br/>
            <strong>③ 비용·쿼터 가드레일:</strong> Fan-out 시 <span class="mono">flash</span>/<span class="mono">flash_lite</span> 강제 및 최대 반복 상한 설정<br/>
            <strong>④ 감사 추적성:</strong> <span class="mono">transcript.jsonl</span> / <span class="mono">transcript_full.jsonl</span> 및 <span class="mono">tool_calls</span> 스트림 영구 보존
          </div>
        </div>
        <div class="card" style="background:#0F172A; color:#E2E8F0; padding:11px 14px;">
          <div class="mono" style="font-size:11px; line-height:1.5;">
<span style="color:#93C5FD;">from</span> google.antigravity <span style="color:#93C5FD;">import</span> Agent, LocalAgentConfig<br/>
<span style="color:#93C5FD;">async with</span> Agent(config) <span style="color:#93C5FD;">as</span> agent:<br/>
&nbsp;&nbsp;res = <span style="color:#93C5FD;">await</span> agent.chat(prompt)<br/>
&nbsp;&nbsp;<span style="color:#93C5FD;">async for</span> call <span style="color:#93C5FD;">in</span> res.tool_calls:<br/>
&nbsp;&nbsp;&nbsp;&nbsp;audit_log(call.name, call.args)
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_html(
        "CHAPTER 06 · SDK & GOVERNANCE",
        "Python SDK 프로덕션 파이프라인 & 엔터프라이즈 거버넌스",
        "google-antigravity SDK 기반 서비스 통합, 실시간 스트리밍 관측 및 4대 보안·비용 통제 체계",
        "Production SDK",
        body,
        "설치: pip install google-antigravity (플랫폼별 compiled runtime 바이너리 포함 wheel 제공)",
        extra,
    ), 900


DIAGRAMS = [
    ("diag_01_evolution_5stages.png", diag_01),
    ("diag_02_orchestration_vs_single.png", diag_02),
    ("diag_03_5camps_radar_matrix.png", diag_03),
    ("diag_04_mcp_a2a_stack.png", diag_04),
    ("diag_05_agy_loop_plan_execute.png", diag_05),
    ("diag_06_customizations_precedence.png", diag_06),
    ("diag_07_subagent_lifecycle.png", diag_07),
    ("diag_08_workspace_isolation.png", diag_08),
    ("diag_09_workflow_fanout_pipeline.png", diag_09),
    ("diag_10_stateful_agent_trajectory.png", diag_10),
    ("diag_11_swarm_board_architecture.png", diag_11),
    ("diag_12_sdk_production_pipeline.png", diag_12),
]


def trim_white_borders(png_path: Path, pad: int = 12) -> None:
    """Trim outer excess whitespace while preserving clean margins."""
    img = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", img.size, (255, 255, 255))
    diff = Image.eval(img, lambda x: x)  # keep reference
    from PIL import ImageChops
    delta = ImageChops.difference(img, bg)
    bbox = delta.getbbox()
    if bbox:
        left, top, right, bottom = bbox
        left = max(0, left - pad)
        top = max(0, top - pad)
        right = min(img.width, right + pad)
        bottom = min(img.height, bottom + pad)
        cropped = img.crop((left, top, right, bottom))
        cropped.save(png_path, format="PNG", optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for filename, builder in DIAGRAMS:
            html_content, height = builder()
            html_path = tmp / f"{filename}.html"
            out_path = OUT_DIR / filename
            html_path.write_text(html_content, encoding="utf-8")

            cmd = [
                str(CHROME_BIN),
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--hide-scrollbars",
                "--force-device-scale-factor=2",
                f"--window-size=1280,{height}",
                f"--screenshot={out_path}",
                f"file://{html_path}",
            ]
            env = os.environ.copy()
            env["HOME"] = "/tmp"
            env["XDG_CONFIG_HOME"] = "/tmp"
            env["XDG_CACHE_HOME"] = "/tmp"
            subprocess.run(cmd, check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            trim_white_borders(out_path, pad=8)
            im = Image.open(out_path)
            print(f"[OK] {filename}: {im.width}x{im.height} ({out_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
