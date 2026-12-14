#!/usr/bin/env python3
"""Build the unified master Markdown guide and print-quality PDF textbook."""

from __future__ import annotations

import html
import os
from pathlib import Path
import re
import subprocess
import markdown

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
PDF_DIR = ROOT_DIR / "pdf"
ASSETS_DIR = ROOT_DIR / "assets"
CHROME_SHELL = Path("/home/andrew/.cache/ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell")

CHAPTER_FILES = [
    ("ch-1", "1장. AI 오케스트레이션의 개념 및 발전 단계", "01_orchestration_concepts_evolution.md"),
    ("ch-2", "2장. 각 모델별·타사 오케스트레이션 현황 (5대 진영 종합 비교)", "02_ecosystem_comparison.md"),
    ("ch-3", "3장. [기초] 단일 에이전트 루프, Plan-Execute, Customizations", "03_level1_foundation.md"),
    ("ch-4", "4장. [초급] 서브에이전트 위임, 워크스페이스 격리, 모델 티어링", "04_level2_beginner_subagents.md"),
    ("ch-5", "5장. [중급] 코드 기반 동적 오케스트레이션 run_workflow & 스케줄링", "05_level3_intermediate_workflows.md"),
    ("ch-6", "6장. [고급] /swarm 멀티 워커 협업, Python SDK 통합, 프로덕션 거버넌스", "06_level4_advanced_swarm_sdk.md"),
]

PRINT_CSS = """
@page {
  size: A4;
  margin: 18mm 15mm 18mm 15mm;
  @top-left {
    content: "Antigravity Orchestration 실무 마스터 가이드";
    font-family: 'NanumSquare_ac', 'Noto Sans CJK KR', sans-serif;
    font-size: 8pt;
    color: #64748B;
    border-bottom: 0.5pt solid #E2E8F0;
    padding-bottom: 4pt;
    margin-bottom: 6pt;
  }
  @top-right {
    content: "L0→L4 Multi-Agent Architecture & Labs";
    font-family: 'NanumSquare_ac', 'Noto Sans CJK KR', sans-serif;
    font-size: 8pt;
    color: #64748B;
    border-bottom: 0.5pt solid #E2E8F0;
    padding-bottom: 4pt;
    margin-bottom: 6pt;
  }
  @bottom-center {
    content: counter(page) " / " counter(pages);
    font-family: 'NanumSquare_ac', 'Noto Sans CJK KR', sans-serif;
    font-size: 8.5pt;
    font-weight: 700;
    color: #475569;
  }
}

@page :first {
  margin: 0;
  @top-left { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  padding: 0;
  font-family: 'NanumSquare_ac', 'NanumSquareRound', 'Noto Sans CJK KR', 'Malgun Gothic', sans-serif;
  font-size: 9.8pt;
  line-height: 1.65;
  color: #1E293B;
  background: #FFFFFF;
}

/* Cover Page */
.cover-page {
  width: 210mm;
  height: 297mm;
  background: linear-gradient(155deg, #0B1120 0%, #172554 55%, #0F172A 100%);
  color: #F8FAFC;
  padding: 24mm 20mm 20mm 20mm;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  page-break-after: always;
}
.cover-badge {
  display: inline-block;
  padding: 5px 14px;
  border-radius: 999px;
  background: rgba(79, 70, 229, 0.35);
  border: 1px solid rgba(129, 140, 248, 0.6);
  color: #C7D2FE;
  font-size: 9.5pt;
  font-weight: 800;
  letter-spacing: 0.06em;
  margin-bottom: 14px;
}
.cover-title {
  font-size: 30pt;
  font-weight: 800;
  line-height: 1.22;
  color: #FFFFFF;
  margin: 0 0 12px 0;
}
.cover-subtitle {
  font-size: 13pt;
  line-height: 1.55;
  color: #CBD5E1;
  margin: 0 0 18px 0;
}
.cover-hero-box {
  border-radius: 14px;
  overflow: hidden;
  border: 1.5px solid rgba(56, 189, 248, 0.35);
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45);
  margin: 8px 0 16px 0;
}
.cover-hero-box img {
  width: 100%;
  height: auto;
  display: block;
}
.cover-meta-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}
.cover-meta-card {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(148, 163, 184, 0.25);
  border-radius: 10px;
  padding: 11px 14px;
}
.cover-meta-lbl {
  font-size: 8pt;
  color: #38BDF8;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.cover-meta-val {
  font-size: 9.8pt;
  color: #F1F5F9;
  font-weight: 700;
  margin-top: 3px;
}
.cover-footer {
  border-top: 1px solid rgba(148, 163, 184, 0.25);
  padding-top: 10px;
  display: flex;
  justify-content: space-between;
  font-size: 8.5pt;
  color: #94A3B8;
}

/* Table of Contents */
.toc-page {
  page-break-after: always;
}
.toc-heading {
  font-size: 18pt;
  font-weight: 800;
  color: #0F172A;
  border-bottom: 2.5px solid #4F46E5;
  padding-bottom: 6px;
  margin-bottom: 11px;
}
.toc-chapter {
  margin-bottom: 9px;
  padding: 7px 12px;
  background: #F8FAFC;
  border: 1px solid #E2E8F0;
  border-left: 4px solid #4F46E5;
  border-radius: 7px;
  break-inside: avoid;
}
.toc-ch-title {
  font-size: 10.2pt;
  font-weight: 800;
  color: #1E293B;
  text-decoration: none;
  display: block;
  margin-bottom: 3px;
}
.toc-sub-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 2px 12px;
}
.toc-sub-list li {
  font-size: 8.3pt;
  color: #475569;
  line-height: 1.4;
}

/* Chapter Sections */
section.chapter {
  page-break-before: always;
}
section.chapter:first-of-type {
  page-break-before: auto;
}

h1 {
  font-size: 16.8pt;
  font-weight: 800;
  color: #0F172A;
  padding-bottom: 8px;
  border-bottom: 2.5px solid #4F46E5;
  margin: 0 0 14px 0;
  break-after: avoid;
}
h2 {
  font-size: 13pt;
  font-weight: 800;
  color: #1E293B;
  margin: 18px 0 8px 0;
  padding-left: 9px;
  border-left: 3.5px solid #0D9488;
  break-after: avoid;
}
h3 {
  font-size: 10.8pt;
  font-weight: 800;
  color: #334155;
  margin: 13px 0 6px 0;
  break-after: avoid;
}
p {
  margin: 0 0 8px 0;
  text-align: left;
  overflow-wrap: anywhere;
}
ul, ol {
  margin: 4px 0 10px 0;
  padding-left: 20px;
}
li {
  margin-bottom: 4px;
}

code {
  font-family: 'D2Coding', 'NanumGothicCoding', monospace;
  font-size: 8.6pt;
  background: #F1F5F9;
  color: #0F172A;
  padding: 1px 5px;
  border-radius: 4px;
  border: 0.5px solid #E2E8F0;
}

pre {
  background: #0F172A;
  color: #E2E8F0;
  padding: 11px 14px;
  border-radius: 8px;
  border-left: 4px solid #4F46E5;
  margin: 8px 0 12px 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 8.2pt;
  line-height: 1.5;
  break-inside: avoid;
}
pre code {
  background: transparent;
  color: inherit;
  padding: 0;
  border: none;
  font-size: inherit;
}

blockquote {
  margin: 10px 0 12px 0;
  padding: 10px 14px;
  background: #EEF2FF;
  border-left: 4px solid #4F46E5;
  border-radius: 0 8px 8px 0;
  color: #1E1B4B;
  font-size: 9.3pt;
  break-inside: avoid;
}
blockquote p:last-child {
  margin-bottom: 0;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin: 10px 0 14px 0;
  font-size: 8.5pt;
  break-inside: auto;
}
thead {
  display: table-header-group;
  break-inside: avoid;
}
tr {
  break-inside: avoid;
}
th {
  background: #1E293B;
  color: #FFFFFF;
  font-weight: 800;
  text-align: left;
  padding: 7px 9px;
  border: 1px solid #334155;
}
td {
  padding: 6.5px 9px;
  border: 1px solid #CBD5E1;
  vertical-align: top;
  overflow-wrap: anywhere;
}
tbody tr:nth-child(even) td {
  background: #F8FAFC;
}

.figure-block {
  margin: 12px 0 14px 0;
  text-align: center;
  break-inside: avoid;
}
.figure-block img {
  max-width: 100%;
  max-height: 115mm;
  width: auto;
  height: auto;
  object-fit: contain;
  display: block;
  margin: 0 auto;
  border-radius: 8px;
  border: 1px solid #E2E8F0;
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.07);
}
.figure-caption {
  font-size: 8.2pt;
  color: #64748B;
  margin-top: 5px;
  font-weight: 700;
}

hr {
  border: none;
  border-top: 1px solid #E2E8F0;
  margin: 14px 0;
}

a {
  color: #4338CA;
  text-decoration: none;
}
"""


def build_master_markdown() -> Path:
    """Combine all 6 chapters into one master Markdown document."""
    lines = [
        "# Antigravity Orchestration 실무 마스터 가이드",
        "",
        "> **과정 유형**: 종일 실무 워크숍 (6~8시간) · **실습 환경**: `agy` CLI / Antigravity IDE · 2.0 App / Python SDK · **통합 실습 프로젝트**: `examples/logpulse`",
        "",
        "![Antigravity Orchestration Cover](../assets/images/cover_hero.png)",
        "",
        "---",
        "",
        "## 전체 목차",
        "",
    ]
    for ch_id, ch_title, fname in CHAPTER_FILES:
        lines.append(f"- [{ch_title}](./{fname})")
    lines.extend(["", "---", ""])

    for _, _, fname in CHAPTER_FILES:
        chapter_text = (DOCS_DIR / fname).read_text(encoding="utf-8").strip()
        lines.append(chapter_text)
        lines.extend(["", "---", ""])

    master_path = DOCS_DIR / "Antigravity_Orchestration_Complete_Guide.md"
    master_path.write_text("\n".join(lines), encoding="utf-8")
    return master_path


def extract_h2_headings(md_text: str) -> list[str]:
    headings: list[str] = []
    for line in md_text.splitlines():
        if line.startswith("## "):
            headings.append(line[3:].strip())
    return headings


def convert_img_paths_for_print(html_str: str) -> str:
    """Resolve relative ../assets/... paths to absolute file:// URIs and wrap figures."""
    abs_assets = f"file://{ASSETS_DIR.as_posix()}"
    html_str = html_str.replace("../assets/", f"{abs_assets}/")

    def _wrap_img(match: re.Match[str]) -> str:
        alt = match.group(1)
        src = match.group(2)
        cap = f'<div class="figure-caption">[그림] {html.escape(alt)}</div>' if alt else ""
        return f'<div class="figure-block"><img src="{src}" alt="{html.escape(alt)}" />{cap}</div>'

    # Replace standalone <p><img ...></p> generated by python-markdown
    html_str = re.sub(
        r'<p>\s*<img[^>]*alt="([^"]*)"[^>]*src="([^"]*)"[^>]*/?>\s*</p>',
        _wrap_img,
        html_str,
    )
    html_str = re.sub(
        r'<p>\s*<img[^>]*src="([^"]*)"[^>]*alt="([^"]*)"[^>]*/?>\s*</p>',
        lambda m: f'<div class="figure-block"><img src="{m.group(1)}" alt="{html.escape(m.group(2))}" /><div class="figure-caption">[그림] {html.escape(m.group(2))}</div></div>',
        html_str,
    )
    return html_str


def format_inline_code(text: str) -> str:
    escaped = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def build_print_html() -> Path:
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "nl2br"]
    )
    toc_items_html = []
    chapters_html = []

    for ch_id, ch_title, fname in CHAPTER_FILES:
        raw_md = (DOCS_DIR / fname).read_text(encoding="utf-8")
        h2s = extract_h2_headings(raw_md)
        sub_lis = "".join(f"<li>• {format_inline_code(h)}</li>" for h in h2s)
        toc_items_html.append(
            f"""
            <div class="toc-chapter">
              <a class="toc-ch-title" href="#{ch_id}">{html.escape(ch_title)}</a>
              <ul class="toc-sub-list">{sub_lis}</ul>
            </div>
            """
        )

        md.reset()
        converted = md.convert(raw_md)
        converted = convert_img_paths_for_print(converted)
        chapters_html.append(f'<section class="chapter" id="{ch_id}">\n{converted}\n</section>')

    cover_img_uri = f"file://{(ASSETS_DIR / 'images' / 'cover_hero.png').as_posix()}"

    full_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<title>Antigravity Orchestration 실무 마스터 가이드</title>
<style>
{PRINT_CSS}
</style>
</head>
<body>

<div class="cover-page">
  <div>
    <div class="cover-badge">GOOGLE ANTIGRAVITY · FULL-DAY WORKSHOP EDITION (2026)</div>
    <h1 class="cover-title" style="border:none; padding:0; color:#FFFFFF; font-size:30pt;">
      Antigravity Orchestration<br/>실무 마스터 가이드
    </h1>
    <p class="cover-subtitle">
      단일 에이전트 루프(L2)부터 코드 기반 워크플로우(L3),<br/>
      자율 멀티에이전트 스웜(L4) 및 Python SDK 프로덕션 통합까지
    </p>
    <div class="cover-hero-box">
      <img src="{cover_img_uri}" alt="Antigravity Orchestration Cover" />
    </div>
  </div>

  <div>
    <div class="cover-meta-grid">
      <div class="cover-meta-card">
        <div class="cover-meta-lbl">Target Audience &amp; Duration</div>
        <div class="cover-meta-val">실무 소프트웨어 개발자 · 종일 워크숍 (6~8시간)</div>
      </div>
      <div class="cover-meta-card">
        <div class="cover-meta-lbl">Supported Surfaces</div>
        <div class="cover-meta-val">agy CLI · Antigravity IDE / 2.0 App · Python SDK</div>
      </div>
      <div class="cover-meta-card">
        <div class="cover-meta-lbl">Ecosystem Coverage</div>
        <div class="cover-meta-val">Google · Anthropic · OpenAI · MS/GitHub · OSS 5대 진영</div>
      </div>
      <div class="cover-meta-card">
        <div class="cover-meta-lbl">Hands-on Progressive Lab</div>
        <div class="cover-meta-val">LogPulse (기초→초급→중급→고급 4단계 점진 확장)</div>
      </div>
    </div>
    <div class="cover-footer" style="margin-top:14px;">
      <span>포함 시각자료: 개념 인포그래픽 5종 + 정밀 기술 다이어그램 12종</span>
      <span>2026-12 Edition</span>
    </div>
  </div>
</div>

<div class="toc-page">
  <div class="toc-heading">목차 (Table of Contents)</div>
  {''.join(toc_items_html)}
  <div style="margin-top:10px; padding:9px 12px; background:#EEF2FF; border-radius:8px; border:1px solid #C7D2FE; font-size:8.4pt; color:#312E81;">
    <strong>실습 프로젝트 경로 안내:</strong> 모든 따라하기 예제는 워크스페이스 내 <code>examples/logpulse/</code>에서
    Python 3 표준 라이브러리만으로 즉시 실행할 수 있으며, <code>level1_foundation</code> ~ <code>level4_advanced</code> 폴더에 단계별 샘플이 수록되어 있습니다.
  </div>
</div>

{''.join(chapters_html)}

</body>
</html>
"""
    html_out = Path("/tmp/antigravity_guide_print.html")
    html_out.write_text(full_html, encoding="utf-8")
    return html_out


def build_pdf(html_path: Path) -> Path:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    pdf_out = PDF_DIR / "Antigravity_Orchestration_Complete_Guide.pdf"
    env = os.environ.copy()
    env["HOME"] = "/tmp"
    env["XDG_CONFIG_HOME"] = "/tmp"
    env["XDG_CACHE_HOME"] = "/tmp"

    cmd = [
        str(CHROME_SHELL),
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_out}",
        f"file://{html_path}",
    ]
    subprocess.run(cmd, check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return pdf_out


def main() -> None:
    master_md = build_master_markdown()
    print(f"[OK] Master Markdown generated: {master_md} ({master_md.stat().st_size // 1024} KB)")
    html_path = build_print_html()
    print(f"[OK] Print HTML generated: {html_path}")
    pdf_path = build_pdf(html_path)
    print(f"[OK] PDF generated: {pdf_path} ({pdf_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
