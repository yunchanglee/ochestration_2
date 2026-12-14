#!/usr/bin/env python3
"""Build a 20-slide 16:9 presentation deck for the Antigravity Orchestration Workshop.

Run with:
  /home/andrew/.local/bin/uv run --offline --with python-pptx --with pillow \
    python3 scripts/build_pptx.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT_DIR / "assets" / "images"
DIAG_DIR = ROOT_DIR / "assets" / "diagrams"
PPT_DIR = ROOT_DIR / "ppt"
OUT_PPTX = PPT_DIR / "Antigravity_Orchestration_Workshop.pptx"

FONT_KR = "Noto Sans CJK KR"
FONT_MONO = "D2Coding"

# Palette
NAVY_DARK = RGBColor(0x0B, 0x11, 0x20)
NAVY_MID = RGBColor(0x17, 0x25, 0x54)
SLATE_DARK = RGBColor(0x1E, 0x29, 0x3B)
SLATE_BG = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INDIGO = RGBColor(0x4F, 0x46, 0xE5)
INDIGO_SOFT = RGBColor(0xEE, 0xF2, 0xFF)
INDIGO_BORDER = RGBColor(0xC7, 0xD2, 0xFE)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_SOFT = RGBColor(0xF0, 0xFD, 0xFA)
CYAN = RGBColor(0x38, 0xBD, 0xF8)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_SOFT = RGBColor(0xFF, 0xFB, 0xEB)
ROSE = RGBColor(0xBE, 0x12, 0x3C)
ROSE_SOFT = RGBColor(0xFF, 0xF1, 0xF2)
TEXT_DARK = RGBColor(0x0F, 0x17, 0x2A)
TEXT_BODY = RGBColor(0x33, 0x41, 0x55)
TEXT_MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER_GRAY = RGBColor(0xCB, 0xD5, 0xE1)


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor,
    line_color: RGBColor | None = None,
    line_pt: float = 1.0,
    rounded: bool = True,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = 0.03
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if line_color is not None:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(line_pt)
    else:
        sh.line.fill.background()
    return sh


def add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    font_size: float = 12.0,
    color: RGBColor = TEXT_BODY,
    bold: bool = False,
    font_name: str = FONT_KR,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.2,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: Iterable[Tuple[str, str]],
    font_size: float = 11.0,
    title_color: RGBColor = TEXT_DARK,
    body_color: RGBColor = TEXT_BODY,
    space_after: float = 5.0,
    line_spacing: float = 1.18,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        if lead:
            r1 = p.add_run()
            r1.text = f"• {lead}: " if body else f"• {lead}"
            r1.font.name = FONT_KR
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = title_color
        if body:
            r2 = p.add_run()
            r2.text = body if lead else f"• {body}"
            r2.font.name = FONT_KR
            r2.font.size = Pt(font_size)
            r2.font.bold = False
            r2.font.color.rgb = body_color
    return tb


def add_image_fit(
    slide,
    img_path: Path,
    box_x: float,
    box_y: float,
    box_w: float,
    box_h: float,
    caption: str | None = None,
    card_bg: RGBColor = WHITE,
    border_color: RGBColor = BORDER_GRAY,
    dark_mode: bool = False,
):
    add_rect(slide, box_x, box_y, box_w, box_h, card_bg, border_color, line_pt=1.0)
    cap_h = 0.32 if caption else 0.0
    pad = 0.08
    avail_w = box_w - pad * 2
    avail_h = box_h - pad * 2 - cap_h

    with PILImage.open(img_path) as im:
        iw, ih = im.size
    ratio = min(avail_w / iw, avail_h / ih)
    draw_w = iw * ratio
    draw_h = ih * ratio
    draw_x = box_x + (box_w - draw_w) / 2.0
    draw_y = box_y + pad + (avail_h - draw_h) / 2.0

    slide.shapes.add_picture(str(img_path), Inches(draw_x), Inches(draw_y), Inches(draw_w), Inches(draw_h))

    if caption:
        cap_color = RGBColor(0xCB, 0xD5, 0xE1) if dark_mode else TEXT_MUTED
        add_textbox(
            slide,
            box_x + 0.08,
            box_y + box_h - cap_h - 0.02,
            box_w - 0.16,
            cap_h,
            caption,
            font_size=9.5,
            color=cap_color,
            bold=True,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
            line_spacing=1.05,
        )


def add_header(slide, badge: str, title: str, subtitle: str, slide_num: int, total_slides: int = 20) -> None:
    set_bg(slide, SLATE_BG)
    # Top accent bar
    add_rect(slide, 0.0, 0.0, 13.333, 0.07, INDIGO, rounded=False)
    # Badge
    add_rect(slide, 0.55, 0.18, 4.35, 0.30, INDIGO_SOFT, INDIGO_BORDER, line_pt=0.8)
    add_textbox(slide, 0.55, 0.18, 4.35, 0.30, badge, font_size=9.5, color=INDIGO, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.05)
    # Slide title & subtitle
    add_textbox(slide, 0.55, 0.52, 11.6, 0.42, title, font_size=21.0, color=TEXT_DARK, bold=True)
    add_textbox(slide, 0.55, 0.94, 11.8, 0.28, subtitle, font_size=11.0, color=TEXT_MUTED)
    # Divider
    add_rect(slide, 0.55, 1.24, 12.23, 0.015, BORDER_GRAY, rounded=False)
    # Footer
    add_textbox(slide, 0.55, 7.12, 8.0, 0.32, "Antigravity Orchestration 실무 마스터 워크숍 (2026)", font_size=9.0, color=TEXT_MUTED, line_spacing=1.05)
    add_textbox(slide, 11.4, 7.12, 1.38, 0.32, f"{slide_num} / {total_slides}", font_size=9.0, color=TEXT_MUTED, bold=True, align=PP_ALIGN.RIGHT, line_spacing=1.05)


def add_section_divider(
    slide,
    part_tag: str,
    title: str,
    subtitle: str,
    highlights: Iterable[Tuple[str, str]],
    img_path: Path,
    img_caption: str,
    slide_num: int,
    total_slides: int = 20,
) -> None:
    set_bg(slide, NAVY_DARK)
    add_rect(slide, 0.0, 0.0, 13.333, 0.08, CYAN, rounded=False)

    add_rect(slide, 0.65, 0.65, 3.2, 0.32, NAVY_MID, CYAN, line_pt=1.0)
    add_textbox(slide, 0.65, 0.65, 3.2, 0.32, part_tag, font_size=10.5, color=CYAN, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.05)

    add_textbox(slide, 0.65, 1.12, 6.1, 1.05, title, font_size=26.0, color=WHITE, bold=True, line_spacing=1.18)
    add_textbox(slide, 0.65, 2.22, 6.1, 0.65, subtitle, font_size=12.5, color=RGBColor(0xCB, 0xD5, 0xE1), line_spacing=1.3)

    add_rect(slide, 0.65, 3.05, 6.0, 3.55, NAVY_MID, RGBColor(0x33, 0x41, 0x55), line_pt=1.0)
    add_textbox(slide, 0.85, 3.22, 5.6, 0.32, "핵심 학습 포인트", font_size=13.0, color=CYAN, bold=True)
    add_bullets(
        slide,
        0.85,
        3.62,
        5.6,
        2.85,
        highlights,
        font_size=11.5,
        title_color=WHITE,
        body_color=RGBColor(0xCB, 0xD5, 0xE1),
        space_after=8.0,
    )

    add_image_fit(
        slide,
        img_path,
        6.95,
        1.15,
        5.75,
        5.45,
        caption=img_caption,
        card_bg=NAVY_MID,
        border_color=RGBColor(0x38, 0xBD, 0xF8),
        dark_mode=True,
    )

    add_textbox(slide, 0.65, 7.10, 8.0, 0.32, "Antigravity Orchestration 실무 마스터 워크숍", font_size=9.0, color=RGBColor(0x94, 0xA3, 0xB8), line_spacing=1.05)
    add_textbox(slide, 11.4, 7.10, 1.38, 0.32, f"{slide_num} / {total_slides}", font_size=9.0, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT, line_spacing=1.05)


def add_table_styled(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    font_size: float = 9.5,
):
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = table_shape.table
    for i, cw in enumerate(col_widths):
        tbl.columns[i].width = Inches(cw)

    # Header row
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = SLATE_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_KR
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    # Data rows
    for r_idx, row_vals in enumerate(rows, start=1):
        bg_c = WHITE if r_idx % 2 == 1 else RGBColor(0xF1, 0xF5, 0xF9)
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.line_spacing = 1.12
            r = p.add_run()
            r.text = val
            r.font.name = FONT_KR
            r.font.size = Pt(font_size - 0.5)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = TEXT_DARK if c_idx == 0 else TEXT_BODY
    return table_shape


def add_notes(slide, text: str) -> None:
    notes = slide.notes_slide
    notes.notes_text_frame.text = text.strip()


def build_presentation() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]
    total = 20

    # ------------------------------------------------------------------
    # Slide 1: Cover
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    set_bg(s1, NAVY_DARK)
    add_rect(s1, 0.0, 0.0, 13.333, 0.09, INDIGO, rounded=False)
    add_rect(s1, 0.65, 0.72, 3.85, 0.34, NAVY_MID, CYAN, line_pt=1.0)
    add_textbox(s1, 0.65, 0.72, 3.85, 0.34, "GOOGLE ANTIGRAVITY WORKSHOP (2026)", font_size=10.5, color=CYAN, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_textbox(s1, 0.65, 1.32, 6.2, 1.45, "Antigravity Orchestration\n실무 마스터 가이드", font_size=34.0, color=WHITE, bold=True, line_spacing=1.18)
    add_textbox(
        s1,
        0.65,
        2.95,
        6.1,
        0.95,
        "단일 에이전트 루프(L2)부터 코드 기반 워크플로우(L3),\n자율 멀티에이전트 스웜(L4) 및 Python SDK 프로덕션 통합까지",
        font_size=14.0,
        color=RGBColor(0xCB, 0xD5, 0xE1),
        line_spacing=1.35,
    )

    meta_cards = [
        ("교육 대상 및 분량", "실무 개발자 · 종일 워크숍 (7시간)"),
        ("실습 환경 (Surface)", "agy CLI · IDE · 2.0 App · Python SDK"),
        ("생태계 비교 범위", "Google · Anthropic · OpenAI · MS · OSS"),
        ("점진 확장 실습", "LogPulse (기초→초급→중급→고급)"),
    ]
    for idx, (lbl, val) in enumerate(meta_cards):
        col = idx % 2
        row = idx // 2
        cx = 0.65 + col * 3.08
        cy = 4.25 + row * 1.15
        add_rect(s1, cx, cy, 2.94, 0.98, NAVY_MID, RGBColor(0x33, 0x41, 0x55), line_pt=1.0)
        add_textbox(s1, cx + 0.14, cy + 0.12, 2.66, 0.25, lbl, font_size=9.5, color=CYAN, bold=True)
        add_textbox(s1, cx + 0.14, cy + 0.42, 2.66, 0.45, val, font_size=11.0, color=WHITE, bold=True)

    add_image_fit(
        s1,
        IMG_DIR / "cover_hero.png",
        7.0,
        1.05,
        5.7,
        5.55,
        caption="Central Coordinator & Multi-Agent Orbital Core",
        card_bg=NAVY_MID,
        border_color=CYAN,
        dark_mode=True,
    )
    add_textbox(s1, 0.65, 7.05, 12.0, 0.26, "포함 자료: 6개 챕터 마스터 교재(MD/PDF) · 17종 시각자료 · LogPulse 4단계 실습 코드", font_size=9.5, color=RGBColor(0x94, 0xA3, 0xB8))
    add_notes(s1, "안녕하세요. 오늘은 단일 프롬프트 활용을 넘어 복수의 전문 AI 에이전트를 설계, 격리, 조율, 검증하는 Antigravity Orchestration 실무 마스터 워크숍을 진행합니다. 이론과 5대 진영 비교부터, 하나의 LogPulse 프로젝트를 기초·초급·중급·고급으로 점진 확장하는 실습까지 하루 과정으로 완주하게 됩니다.")

    # ------------------------------------------------------------------
    # Slide 2: Roadmap & Learning Objectives
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "WORKSHOP OVERVIEW", "전체 워크숍 로드맵 & 핵심 학습 목표", "7시간 종일 과정 타임테이블과 과정 수료 후 확보하게 될 4대 실무 역량", 2, total)

    add_rect(s2, 0.55, 1.38, 12.23, 0.58, INDIGO_SOFT, INDIGO_BORDER, line_pt=1.2)
    add_textbox(
        s2, 0.72, 1.43, 11.9, 0.48,
        "핵심 테제: 오케스트레이션의 본질은 '에이전트를 많이 띄우는 것'이 아니라 '컨텍스트 격리 + 역할별 최소 권한 + 제어력·자율성 균형'입니다.",
        font_size=12.5, color=INDIGO, bold=True, valign=MSO_ANCHOR.MIDDLE,
    )

    add_textbox(s2, 0.55, 2.10, 7.4, 0.30, "종일 워크숍 타임테이블 (총 7시간)", font_size=13.5, color=TEXT_DARK, bold=True)
    add_table_styled(
        s2,
        0.55,
        2.44,
        7.45,
        4.45,
        ["시간 (분량)", "모듈", "핵심 내용 및 실습"],
        [
            ["09:30~10:20 (50분)", "1장. 개념 및 발전", "단일 에이전트 한계, L0→L4 진화, 6대 설계 패턴"],
            ["10:20~11:20 (60분)", "2장. 5대 진영 비교", "Google·Anthropic·OpenAI·MS·OSS, MCP & A2A"],
            ["11:30~12:30 (60분)", "3장. [기초] Level 1", "Plan-Execute, Rules/Skills/Hooks + Lab 1"],
            ["13:30~14:40 (70분)", "4장. [초급] Level 2", "Subagents, Reactive Wakeup, branch 격리 + Lab 2"],
            ["14:50~16:00 (70분)", "5장. [중급] Level 3", "run_workflow, JSON Schema, schedule + Lab 3"],
            ["16:10~17:30 (80분)", "6장. [고급] Level 4", "/swarm, Python SDK, 거버넌스 + Lab 4"],
        ],
        [1.95, 1.85, 3.65],
        font_size=10.0,
    )

    add_textbox(s2, 8.22, 2.10, 4.55, 0.30, "수료 후 달성 역량", font_size=13.5, color=TEXT_DARK, bold=True)
    goals = [
        ("1. 아키텍처 선택 기준", "단일 루프, 서브에이전트, 코드 워크플로우, 스웜 중 문제에 맞는 최적 단계 선정"),
        ("2. 5대 생태계 비교 역량", "Antigravity·Claude Code·OpenAI SDK·MS·LangGraph 간 장단점 및 프로토콜 활용"),
        ("3. 충돌·비용 통제 설계", "Git Worktree(branch) 격리, 모델 티어링, Progressive Disclosure 스킬 적용"),
        ("4. 프로덕션 파이프라인 통합", "google-antigravity SDK 스트리밍과 보안·감사 거버넌스 체계 구축"),
    ]
    for i, (gt, gd) in enumerate(goals):
        gy = 2.44 + i * 1.12
        add_rect(s2, 8.22, gy, 4.56, 1.00, WHITE, BORDER_GRAY, line_pt=1.0)
        add_rect(s2, 8.22, gy, 0.08, 1.00, TEAL if i % 2 else INDIGO, rounded=False)
        add_textbox(s2, 8.42, gy + 0.08, 4.25, 0.28, gt, font_size=11.5, color=TEXT_DARK, bold=True)
        add_textbox(s2, 8.42, gy + 0.38, 4.25, 0.56, gd, font_size=10.0, color=TEXT_BODY)

    add_notes(s2, "전체 교육은 오전 이론과 비교, 오후 집중 핸즈온 실습으로 구성됩니다. 특히 모든 실습은 단일 프로젝트인 LogPulse를 점진적으로 확장하는 방식이라, 레벨이 올라갈수록 오케스트레이션이 왜 필요한지 체감할 수 있습니다.")

    # ------------------------------------------------------------------
    # Slide 3: Chapter 1 Divider
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    add_section_divider(
        s3,
        "PART 01 · CONCEPTS",
        "1장. AI 오케스트레이션의\n개념 및 발전 단계",
        "단일 LLM 대화의 구조적 한계를 진단하고,\nL0부터 L4 스웜까지의 진화와 핵심 설계 패턴을 학습합니다.",
        [
            ("왜 쪼개야 하는가?", "Context Rot, Tool Confusion, 직렬 지연, 단일 모델 비용 문제 해결"),
            ("5단계 성숙도 모델", "L0 단발 → L1 체인/RAG → L2 단일 에이전트 → L3 워크플로우 → L4 스웜"),
            ("실무 6대 설계 패턴", "Chaining, Routing, Fan-out, Orchestrator-Workers, Evaluator, Swarm"),
        ],
        IMG_DIR / "evolution_timeline_visual.png",
        "L0 단발 채팅에서 L4 자율 스웜까지의 5단계 진화",
        3,
        total,
    )
    add_notes(s3, "1장에서는 왜 우리가 프롬프트 엔지니어링을 넘어 오케스트레이션 엔지니어링으로 가야 하는지, 그 근본 이유와 역사적 진화 단계를 다룹니다.")

    # ------------------------------------------------------------------
    # Slide 4: Why Orchestration? Context Isolation
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "CHAPTER 01 · WHY ORCHESTRATION", "왜 오케스트레이션인가? 단일 에이전트의 4대 한계", "방대한 탐색 로그가 하나의 컨텍스트에 누적될 때 발생하는 구조적 붕괴와 격리 해법", 4, total)

    add_image_fit(
        s4,
        DIAG_DIR / "diag_02_orchestration_vs_single.png",
        0.55,
        1.40,
        7.45,
        5.55,
        caption="Before(단일 컨텍스트 포화) vs After(역할별 컨텍스트 격리)",
    )

    add_textbox(s4, 8.20, 1.40, 4.58, 0.30, "단일 스레드 병목의 4가지 원인", font_size=13.5, color=TEXT_DARK, bold=True)
    causes = [
        ("1. 컨텍스트 부패 (Context Rot)", "대량 grep·에러 로그 누적으로 초기 핵심 규칙(AGENTS.md)을 망각하는 현상", ROSE, ROSE_SOFT),
        ("2. 도구 혼란 (Tool Confusion)", "30개 이상 도구 스키마 동시 노출 시 오선택 및 무한 재시도 루프 발생", AMBER, AMBER_SOFT),
        ("3. 직렬 지연 (Sequential Latency)", "20개 파일 리뷰를 하나씩 순차 처리하여 대기 시간이 선형 폭증", INDIGO, INDIGO_SOFT),
        ("4. 비용-성능 비효율", "단순 파일 목록 추출까지 최고가 추론 모델(Pro)을 사용해 토큰 낭비", TEAL, TEAL_SOFT),
    ]
    for i, (ct, cd, ac, bgc) in enumerate(causes):
        cy = 1.78 + i * 1.30
        add_rect(s4, 8.20, cy, 4.58, 1.18, bgc, BORDER_GRAY, line_pt=1.0)
        add_rect(s4, 8.20, cy, 0.08, 1.18, ac, rounded=False)
        add_textbox(s4, 8.38, cy + 0.10, 4.28, 0.28, ct, font_size=11.8, color=TEXT_DARK, bold=True)
        add_textbox(s4, 8.38, cy + 0.42, 4.28, 0.68, cd, font_size=10.2, color=TEXT_BODY)

    add_notes(s4, "단일 에이전트 창에 수만 토큰의 테스트 로그와 검색 결과를 계속 쌓으면 정확도가 급격히 떨어집니다. 오케스트레이션은 대용량 탐색을 서브에이전트의 격리된 컨텍스트에 가두고 정제된 요약 JSON만 코디네이터에게 올려보냄으로써 이 문제를 해결합니다.")

    # ------------------------------------------------------------------
    # Slide 5: 5 Stages Evolution
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "CHAPTER 01 · EVOLUTION", "AI 오케스트레이션 5단계 진화 로드맵 (L0 → L4)", "예측 가능성(결정론)과 자율성(복잡도 해결)의 균형점을 찾는 2D 포지셔닝", 5, total)

    add_image_fit(
        s5,
        DIAG_DIR / "diag_01_evolution_5stages.png",
        0.55,
        1.38,
        12.23,
        4.35,
        caption="AI 오케스트레이션 L0~L4 단계별 특징 및 자율성-제어력 2D 포지셔닝",
    )

    takeaways = [
        ("L0~L1 (정적 응답)", "단발 채팅 및 고정 체인/RAG. 예외 상황에서 동적 복구 불가"),
        ("L2 (단일 에이전트)", "ReAct 루프로 자율 탐색·수정 가능. 소규모 단일 작업에 최적"),
        ("L3 (코드 워크플로우)", "parallel/pipeline + 스키마 계약 + 서브에이전트로 실무 재현성 극대화"),
        ("L4 (자율 스웜)", "공유 보드 위 코디네이터·워커·적대적 검증자 협업. 대규모 장시간 과업"),
    ]
    for i, (tk, td) in enumerate(takeaways):
        tx = 0.55 + i * 3.10
        add_rect(s5, tx, 5.88, 2.94, 1.12, WHITE, BORDER_GRAY, line_pt=1.0)
        add_textbox(s5, tx + 0.12, 5.96, 2.70, 0.28, tk, font_size=11.0, color=INDIGO, bold=True)
        add_textbox(s5, tx + 0.12, 6.26, 2.70, 0.68, td, font_size=9.8, color=TEXT_BODY)

    add_notes(s5, "여기서 가장 중요한 아키텍처 원칙은 '무조건 L4 스웜이 최고가 아니다'라는 점입니다. 반복적이고 스키마가 명확한 공정은 L3 코드 워크플로우가 훨씬 싸고 예측 가능하며, 경계가 모호하고 다학제 병렬 협력이 필요할 때 L4 스웜을 선택합니다.")

    # ------------------------------------------------------------------
    # Slide 6: 6 Patterns & Decision Tree
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "CHAPTER 01 · DESIGN PATTERNS", "실무 6대 오케스트레이션 설계 패턴 & 선택 가이드", "문제의 결정론 수준과 병렬화 요구에 따른 패턴 매핑", 6, total)

    add_textbox(s6, 0.55, 1.38, 7.85, 0.30, "핵심 6대 설계 패턴 비교", font_size=13.5, color=TEXT_DARK, bold=True)
    add_table_styled(
        s6,
        0.55,
        1.72,
        7.85,
        5.20,
        ["패턴명", "동작 구조", "적합한 실무 사례", "Antigravity 구현"],
        [
            ["1. Prompt Chaining", "A 출력 → 게이트 검증 → B 입력", "스펙 → API 코드 → 테스트 생성", "Plan Mode + update_steps"],
            ["2. Routing", "입력 의도 분류 후 전문가 분기", "보안/성능/일반 문의 라우팅", "Skills(SKILL.md) 자동 선택"],
            ["3. Parallelization", "독립 리스트 Fan-out 후 집계", "30개 파일 동시 정적 코드 리뷰", "run_workflow parallel()"],
            ["4. Orchestrator-Workers", "매니저가 작업 분할 후 워커 위임", "다중 모듈 동시 기능 개발", "invoke_subagent (branch)"],
            ["5. Evaluator-Optimizer", "생성자와 평가자가 통과 시까지 반복", "테스트 통과·린트 0건 루프", "Stateful reviewer = agent()"],
            ["6. Shared-Board Swarm", "보드 기반 코디·워커·검증자 협업", "신규 풀스택 구축·대규모 이관", "/swarm + Adversarial Verifier"],
        ],
        [1.75, 2.15, 2.15, 1.80],
        font_size=9.5,
    )

    add_rect(s6, 8.60, 1.72, 4.18, 5.20, WHITE, BORDER_GRAY, line_pt=1.0)
    add_rect(s6, 8.60, 1.72, 4.18, 0.42, SLATE_DARK, rounded=False)
    add_textbox(s6, 8.75, 1.72, 3.88, 0.42, "실무 단계 선택 의사결정 트리", font_size=12.5, color=WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s6,
        8.75,
        2.28,
        3.88,
        4.45,
        [
            ("Q1. 단일 파일 / 50k 토큰 이내?", "YES → L2 단일 에이전트 (Plan-Execute + Rules/Skills)로 충분"),
            ("Q2. 파일 순회·JSON 출력 고정?", "YES → L3 코드 기반 run_workflow (parallel + schema)"),
            ("Q3. 2~5개 독립 탐색·병렬 구현?", "YES → L3 서브에이전트 (invoke_subagent + branch 격리)"),
            ("Q4. 동적 조율·적대적 검증 필요?", "YES → L4 자율 스웜 (/swarm + Shared Board)"),
            ("안티패턴 경고", "단순 작업에 스웜을 남용하면 부트스트랩 지연과 토큰 비용만 증가"),
        ],
        font_size=10.5,
        space_after=10.0,
    )

    add_notes(s6, "실무에서 가장 빈번히 쓰이는 6가지 패턴입니다. 특히 3번 Fan-out과 4번 Orchestrator-Workers, 5번 Evaluator-Optimizer는 오늘 오후 Lab 2와 Lab 3에서 직접 코드로 실행해 보게 됩니다.")

    # ------------------------------------------------------------------
    # Slide 7: Chapter 2 Divider
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    add_section_divider(
        s7,
        "PART 02 · ECOSYSTEM",
        "2장. 각 모델별·타사\n오케스트레이션 현황",
        "2026년 5대 AI 진영의 오케스트레이션 아키텍처와\nMCP · A2A 개방형 표준 프로토콜 수렴 흐름을 분석합니다.",
        [
            ("5대 진영 비교", "Google · Anthropic · OpenAI · Microsoft/GitHub · LangGraph/CrewAI/Cursor"),
            ("표준 프로토콜 2축", "MCP(에이전트↔도구/데이터) + A2A(에이전트↔에이전트 상호운용)"),
            ("Antigravity 포지셔닝", "CLI·IDE·App·SDK 통합 + L1~L4 단일 프로젝트 점진 확장"),
        ],
        IMG_DIR / "ecosystem_landscape_visual.png",
        "5대 AI 플랫폼 허브와 중앙 개방형 프로토콜(MCP·A2A) 브리지",
        7,
        total,
    )
    add_notes(s7, "2장에서는 Google Antigravity뿐 아니라 Anthropic, OpenAI, Microsoft, 오픈소스 진영이 어떤 철학으로 멀티에이전트를 구현했는지 비교해 봅니다.")

    # ------------------------------------------------------------------
    # Slide 8: 4-Layer Stack & Big 3
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    add_header(s8, "CHAPTER 02 · STANDARD STACK", "2026 표준 멀티에이전트 4계층 스택 & Big 3 분석", "Surface – Orchestration – Protocol(MCP/A2A) – Runtime 계층 및 Big 3 핵심 추상화", 8, total)

    add_image_fit(
        s8,
        DIAG_DIR / "diag_04_mcp_a2a_stack.png",
        0.55,
        1.38,
        7.30,
        5.55,
        caption="2026 표준 멀티에이전트 아키텍처 4계층 스택 (MCP + A2A)",
    )

    big3 = [
        ("Google (Antigravity · ADK · A2A)", "CLI(agy)/IDE/2.0 App/SDK 일체화. Plan-Execute, Subagents, run_workflow, /swarm 풀스택 및 A2A 표준 주도", INDIGO),
        ("Anthropic (Claude Code · Agent Teams)", ".claude/agents 컨텍스트 격리·권한 샌드박싱, Agent Teams 파일 락킹·tmux 분할, MCP 표준 창시", TEAL),
        ("OpenAI (Codex · Agents SDK)", "Handoffs(제어권 완전 이관) vs Agents as Tools(매니저 종합), History Filtering & on_handoff 훅", CYAN),
    ]
    for i, (bt, bd, bc) in enumerate(big3):
        by = 1.40 + i * 1.85
        add_rect(s8, 8.05, by, 4.73, 1.70, WHITE, BORDER_GRAY, line_pt=1.0)
        add_rect(s8, 8.05, by, 0.09, 1.70, bc, rounded=False)
        add_textbox(s8, 8.24, by + 0.12, 4.42, 0.34, bt, font_size=12.0, color=TEXT_DARK, bold=True)
        add_textbox(s8, 8.24, by + 0.52, 4.42, 1.05, bd, font_size=10.3, color=TEXT_BODY, line_spacing=1.25)

    add_notes(s8, "도구 연결은 Anthropic의 MCP로, 에이전트 간 협업은 Google의 A2A로 표준이 수렴하고 있습니다. OpenAI Agents SDK의 Handoffs와 Agents as Tools 구분은 실무 설계 시 매우 유용한 멘탈 모델입니다.")

    # ------------------------------------------------------------------
    # Slide 9: 5-Camp Comparison Matrix & Antigravity Edge
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    add_header(s9, "CHAPTER 02 · BENCHMARK", "5대 진영 종합 비교 & Antigravity의 차별점", "Microsoft/GitHub · 오픈소스(LangGraph/CrewAI/Cursor) 비교 및 플랫폼 선택 기준", 9, total)

    add_image_fit(
        s9,
        DIAG_DIR / "diag_03_5camps_radar_matrix.png",
        0.55,
        1.36,
        12.23,
        3.95,
        caption="2026 5대 AI 진영 오케스트레이션 역량 비교 매트릭스",
    )

    add_rect(s9, 0.55, 5.44, 5.95, 1.56, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s9, 0.72, 5.52, 5.60, 0.28, "MS/GitHub & 오픈소스 진영 핵심 요약", font_size=11.8, color=TEXT_DARK, bold=True)
    add_bullets(
        s9, 0.72, 5.82, 5.60, 1.12,
        [
            ("MS Agent Framework", "AutoGen(동적 대화)+Semantic Kernel(결정론) 통합, GitHub 이슈→PR 에이전트"),
            ("LangGraph / CrewAI / Cursor", "LangGraph DB 체크포인트(HITL 최강), CrewAI Flows, Cursor Worktrees 병렬"),
        ],
        font_size=9.8, space_after=4.0,
    )

    add_rect(s9, 6.70, 5.44, 6.08, 1.56, INDIGO_SOFT, INDIGO_BORDER, line_pt=1.2)
    add_textbox(s9, 6.88, 5.52, 5.75, 0.28, "Antigravity만의 4대 차별적 강점", font_size=11.8, color=INDIGO, bold=True)
    add_bullets(
        s9, 6.88, 5.82, 5.75, 1.12,
        [
            ("일관된 사다리", "동일 .agents/ 위에서 단일 루프→서브에이전트→워크플로우→스웜 확장"),
            ("네이티브 엔진", "run_workflow(parallel/pipeline/schema) + Zero-Token Waiting + Swarm Board"),
        ],
        font_size=9.8, space_after=4.0,
    )

    add_notes(s9, "특정 벤더 락인을 피하고 장기 실행 상태 머신(Postgres 체크포인트)이 중요하다면 LangGraph가 최선이며, 개발자 생산성과 L1~L4 통합 워크플로우, 네이티브 스웜 관측성이 필요할 때는 Antigravity가 매우 강력한 선택지입니다.")

    # ------------------------------------------------------------------
    # Slide 10: Progressive Lab Intro (LogPulse)
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    add_header(s10, "HANDS-ON PROJECT · LOGPULSE", "실습 시나리오: 점진 확장 미니 프로젝트 'LogPulse'", "하나의 Python 로그 분석 CLI 프로젝트를 기초(L1)부터 고급(L4)까지 단계적으로 진화", 10, total)

    add_image_fit(
        s10,
        IMG_DIR / "progressive_project_visual.png",
        0.55,
        1.42,
        6.55,
        5.45,
        caption="LogPulse 4단계 점진 확장 파이프라인",
    )

    add_rect(s10, 7.30, 1.42, 5.48, 1.35, SLATE_DARK, rounded=True)
    add_textbox(s10, 7.48, 1.48, 5.12, 0.32, "실습 프로젝트 빠른 확인 (Python 3 표준 라이브러리)", font_size=11.0, color=CYAN, bold=True, line_spacing=1.05)
    add_textbox(
        s10, 7.48, 1.82, 5.12, 0.85,
        "cd examples/logpulse\nPYTHONPATH=src python3 -m unittest discover -s tests -v\nPYTHONPATH=src python3 -m logpulse.cli sample_logs/app_sample.log",
        font_size=9.5, color=WHITE, font_name=FONT_MONO, line_spacing=1.35,
    )

    labs = [
        ("Lab 1 [기초] Customizations", "AGENTS.md, python-style.md, log-triage SKILL.md, hooks.json 적용"),
        ("Lab 2 [초급] Subagents & Worktree", "보안·성능·테스트 3인 병렬 감사 + branch 격리 구현 후 병합"),
        ("Lab 3 [중급] run_workflow & Cron", "다중 파일 Fan-out 리뷰, Stateful 검증 루프, schedule 헬스체크"),
        ("Lab 4 [고급] /swarm & SDK", "JSONL+이상탐지+적대적 검증 스웜 편대 & sdk_orchestrator.py 실행"),
    ]
    for i, (lt, ld) in enumerate(labs):
        ly = 2.92 + i * 0.99
        add_rect(s10, 7.30, ly, 5.48, 0.88, WHITE, BORDER_GRAY, line_pt=1.0)
        add_textbox(s10, 7.46, ly + 0.08, 5.16, 0.26, lt, font_size=11.2, color=INDIGO, bold=True)
        add_textbox(s10, 7.46, ly + 0.36, 5.16, 0.44, ld, font_size=9.8, color=TEXT_BODY)

    add_notes(s10, "이제부터 실습할 LogPulse는 외부 라이브러리 없이 표준 Python만으로 돌아갑니다. 샘플 로그 안에는 DB 풀 고갈 500 에러, 브루트포스 401/403, SQLi 시도, 평문 Bearer 토큰 노출, 깨진 라인 등 실무적인 장애 패턴을 심어 두었습니다.")

    # ------------------------------------------------------------------
    # Slide 11: Level 1 Foundation - Core Loop & Surfaces
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank_layout)
    add_header(s11, "CHAPTER 03 · LEVEL 1 FOUNDATION", "[기초] 단일 에이전트 루프, Plan-Execute, 실행 정책", "Planning Model과 Execution Model의 2단계 협동 및 4단계 샌드박스 보안 경계", 11, total)

    add_image_fit(
        s11,
        DIAG_DIR / "diag_05_agy_loop_plan_execute.png",
        0.55,
        1.40,
        7.30,
        5.50,
        caption="Plan-Execute-Verify 2단계 전환 및 enter_plan_mode 복귀 메커니즘",
    )

    add_textbox(s11, 8.05, 1.40, 4.73, 0.30, "Antigravity 4대 Surface", font_size=12.5, color=TEXT_DARK, bold=True)
    add_table_styled(
        s11, 8.05, 1.72, 4.73, 2.25,
        ["Surface", "핵심 용도"],
        [
            ["agy CLI", "터미널 TUI, /plan·/swarm, 스크립트 연동"],
            ["Antigravity IDE", "Tab 자동완성, Inline(Ctrl+I), Visual Diff"],
            ["Antigravity 2.0", "데스크톱 멀티 프로젝트, Swarm Board(Alt+S)"],
            ["Python SDK", "CI/CD·서비스 내장(google-antigravity)"],
        ],
        [1.55, 3.18],
        font_size=9.5,
    )

    add_rect(s11, 8.05, 4.12, 4.73, 2.78, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s11, 8.22, 4.22, 4.40, 0.30, "Plan-Execute & 샌드박스 실무 수칙", font_size=12.0, color=INDIGO, bold=True)
    add_bullets(
        s11, 8.22, 4.58, 4.40, 2.22,
        [
            ("항상 /plan 선행", "복잡한 리팩토링은 검증 기준(Verification) 합의 후 실행"),
            ("2회 실패 시 반납", "무작정 3차 추측 금지, enter_plan_mode()로 계획 재수립"),
            ("기본 샌드박스", "실무에서는 proceed-in-sandbox 정책으로 외부 유출 차단"),
        ],
        font_size=10.0, space_after=6.0,
    )

    add_notes(s11, "기초 단계에서 가장 중요한 습관은 /plan 모드로 먼저 설계와 검증 기준을 합의하는 것입니다. 실행 모델이 2번 연속 실패했을 때 스스로 계획을 멈추고 enter_plan_mode로 돌아가는 구조가 드리프트를 막아줍니다.")

    # ------------------------------------------------------------------
    # Slide 12: Level 1 Customizations & Lab 1
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank_layout)
    add_header(s12, "CHAPTER 03 · CUSTOMIZATIONS & LAB 1", "[기초] Customizations 5대 축 & Lab 1 따라하기", "Progressive Disclosure(SKILL.md)로 컨텍스트를 아끼면서 팀 규칙과 Runbook을 강제", 12, total)

    add_image_fit(
        s12,
        DIAG_DIR / "diag_06_customizations_precedence.png",
        0.55,
        1.40,
        7.30,
        5.50,
        caption="Workspace → Declared → Global → Built-in 우선순위 및 5대 축",
    )

    add_rect(s12, 8.05, 1.40, 4.73, 5.50, WHITE, BORDER_GRAY, line_pt=1.0)
    add_rect(s12, 8.05, 1.40, 4.73, 0.42, INDIGO, rounded=False)
    add_textbox(s12, 8.22, 1.40, 4.40, 0.42, "Lab 1: LogPulse 기초 실습 (따라하기)", font_size=12.5, color=WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s12, 8.22, 1.94, 4.40, 3.35,
        [
            ("Lab 1-1 (/plan)", "parser.py·analyzer.py 개선 계획 승인 후 리팩토링"),
            ("Lab 1-2 (Rules)", "AGENTS.md + python-style.md 복사 후 새 대화에서 테스트·docstring 자동 준수 확인"),
            ("Lab 1-3 (Skill)", "log-triage/SKILL.md: 초기엔 YAML 설명만 로드 → '@app_sample.log 장애 분석' 시 본문 활성화"),
            ("Lab 1-4 (Hooks)", "hooks.json PreToolUse 위험명령 차단 & PostToolUse compileall 구문 검사"),
        ],
        font_size=10.0, space_after=8.0,
    )
    add_rect(s12, 8.22, 5.45, 4.38, 1.28, SLATE_DARK, rounded=True)
    add_textbox(
        s12, 8.34, 5.52, 4.14, 1.14,
        "# Lab 1 규칙·스킬 활성화 명령\ncp level1_foundation/AGENTS.md .\ncp -r level1_foundation/.agents .\n# 이후 agy에서 @sample_logs/app_sample.log 분석 요청",
        font_size=9.2, color=CYAN, font_name=FONT_MONO, line_spacing=1.35,
    )

    add_notes(s12, "모든 매뉴얼을 AGENTS.md에 다 넣으면 컨텍스트가 금방 찹니다. 항상 지켜야 할 불변 규칙만 AGENTS.md에 두고, 장애 분석 절차 같은 Runbook은 SKILL.md로 분리해 Progressive Disclosure로 필요할 때만 로드시키는 것이 핵심입니다.")

    # ------------------------------------------------------------------
    # Slide 13: Level 2 Subagents Lifecycle
    # ------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank_layout)
    add_header(s13, "CHAPTER 04 · LEVEL 2 SUBAGENTS", "[초급] 서브에이전트 비동기 위임 & Reactive Wakeup", "대용량 탐색 노이즈를 격리하고 폴링 없이 병렬 실행 결과를 자동 수신하는 구조", 13, total)

    add_image_fit(
        s13,
        DIAG_DIR / "diag_07_subagent_lifecycle.png",
        0.55,
        1.40,
        7.55,
        5.50,
        caption="서브에이전트 비동기 실행 → Reactive Wakeup → send_message 시퀀스",
    )

    add_textbox(s13, 8.30, 1.40, 4.48, 0.30, "서브에이전트 핵심 도구 4종", font_size=12.5, color=TEXT_DARK, bold=True)
    tools4 = [
        ("define_subagent", "커스텀 타입 정의 (EnableWriteTools=False가 기본 안전값)"),
        ("invoke_subagent", "한 턴에 여러 번 호출 시 즉시 병렬 기동, conversationId 반환"),
        ("send_message", "완료된 서브에이전트를 새로 띄우지 않고 후속 질문으로 재활용"),
        ("manage_subagents", "list / kill / kill_all 관리 (kill 시 branch/share 작업공간 삭제)"),
    ]
    for i, (tn, td) in enumerate(tools4):
        ty = 1.76 + i * 0.92
        add_rect(s13, 8.30, ty, 4.48, 0.82, WHITE, BORDER_GRAY, line_pt=1.0)
        add_textbox(s13, 8.44, ty + 0.04, 4.20, 0.30, tn, font_size=11.0, color=INDIGO, bold=True, font_name=FONT_MONO, line_spacing=1.05)
        add_textbox(s13, 8.44, ty + 0.34, 4.20, 0.44, td, font_size=9.8, color=TEXT_BODY)

    add_rect(s13, 8.30, 5.52, 4.48, 1.38, AMBER_SOFT, AMBER, line_pt=1.0)
    add_textbox(s13, 8.44, 5.60, 4.20, 0.26, "절대 수칙: 폴링(Polling) 금지", font_size=11.0, color=AMBER, bold=True)
    add_textbox(
        s13, 8.44, 5.90, 4.20, 0.90,
        "sleep 루프로 상태를 확인하지 않습니다. 부모 에이전트가 턴을 종료하면 서브에이전트 완료 시 시스템이 자동으로 깨워(Reactive Wakeup) 결과를 주입합니다.",
        font_size=9.8, color=TEXT_BODY,
    )

    add_notes(s13, "서브에이전트는 동기 함수가 아니라 백그라운드 비동기 에이전트입니다. 한 턴에 3개의 invoke_subagent를 동시에 호출하고 턴을 마치면, 3명이 병렬로 일한 뒤 시스템이 Reactive Wakeup으로 부모를 다시 깨워줍니다.")

    # ------------------------------------------------------------------
    # Slide 14: Level 2 Isolation, Tiering & Lab 2
    # ------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank_layout)
    add_header(s14, "CHAPTER 04 · ISOLATION, TIERING & LAB 2", "[초급] 워크스페이스 격리 · 모델 티어링 & Lab 2", "Git Worktree(branch)로 병렬 파일 충돌을 원천 차단하고 작업 난이도별 모델을 라우팅", 14, total)

    add_image_fit(
        s14,
        DIAG_DIR / "diag_08_workspace_isolation.png",
        0.55,
        1.36,
        12.23,
        3.55,
        caption="workspace='inherit' | 'share' | 'branch' 격리 비교 및 flash_lite~pro 티어링",
    )

    add_rect(s14, 0.55, 5.05, 5.95, 1.95, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s14, 0.72, 5.13, 5.60, 0.28, "Lab 2-1: 읽기 전용 3인 병렬 감사 (Fan-out)", font_size=11.5, color=INDIGO, bold=True)
    add_bullets(
        s14, 0.72, 5.44, 5.60, 1.48,
        [
            ("Security Auditor (flash)", "Bearer 토큰·이메일 평문 노출 및 로그 인젝션 점검"),
            ("Performance Analyst (flash)", "parse_file 대용량 메모리 적재·O(N) 병목 분석"),
            ("Test Coverage (flash_lite)", "빈 파일·미종료 따옴표 등 누락 엣지 케이스 추출"),
        ],
        font_size=9.8, space_after=4.0,
    )

    add_rect(s14, 6.70, 5.05, 6.08, 1.95, TEAL_SOFT, TEAL, line_pt=1.0)
    add_textbox(s14, 6.88, 5.13, 5.75, 0.28, "Lab 2-2 & 2-3: branch 격리 병렬 구현 & send_message", font_size=11.5, color=TEAL, bold=True)
    add_bullets(
        s14, 6.88, 5.44, 5.75, 1.48,
        [
            ("define_subagent", "EnableWriteTools=True 커스텀 개발자 정의"),
            ("동시 branch 수정", "Worker A(토큰 마스킹) + Worker B(iter_parse_file 스트리밍) 충돌 없이 구현"),
            ("병합 후 정리", "메인 작업본에 diff 통합·테스트 통과 후 kill_all & send_message 재활용"),
        ],
        font_size=9.8, space_after=4.0,
    )

    add_notes(s14, "여러 워커가 동시에 코드를 고쳐야 한다면 반드시 workspace='branch'를 사용하세요. 그리고 아주 중요한 점은 kill을 호출하면 격리 폴더가 사라지므로 반드시 변경 사항을 메인에 병합한 뒤에 종료해야 합니다.")

    # ------------------------------------------------------------------
    # Slide 15: Level 3 run_workflow
    # ------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank_layout)
    add_header(s15, "CHAPTER 05 · LEVEL 3 WORKFLOWS", "[중급] 코드 기반 동적 오케스트레이션 (run_workflow)", "Python 제어 흐름과 JSON Schema 계약으로 반복문·Fan-out·재현성을 100% 보장", 15, total)

    add_image_fit(
        s15,
        DIAG_DIR / "diag_09_workflow_fanout_pipeline.png",
        0.55,
        1.40,
        7.55,
        5.50,
        caption="phase('Discover') → parallel() Fan-out → JSON Schema finish 검증 → 집계",
    )

    add_rect(s15, 8.30, 1.40, 4.48, 2.85, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s15, 8.46, 1.48, 4.16, 0.28, "run_workflow 핵심 프리미티브", font_size=12.0, color=TEXT_DARK, bold=True)
    add_bullets(
        s15, 8.46, 1.80, 4.16, 2.35,
        [
            ("phase(name)", "단계별 UI 카드/로그 그룹화"),
            ("parallel / pipeline", "동시 Fan-out(Fail-Fast) vs 순차 직렬 실행"),
            ("schema (필수)", "JSON Schema로 finish 결과 강제 검증"),
            ("call_tool(name)", "LLM 추론 없이 스크립트에서 직접 도구 호출"),
        ],
        font_size=10.0, space_after=5.0,
    )

    add_rect(s15, 8.30, 4.40, 4.48, 2.50, INDIGO_SOFT, INDIGO_BORDER, line_pt=1.2)
    add_textbox(s15, 8.46, 4.48, 4.16, 0.28, "Lab 3-1: 다중 파일 Fan-out 코드 리뷰", font_size=11.5, color=INDIGO, bold=True)
    add_bullets(
        s15, 8.46, 4.80, 4.16, 2.00,
        [
            ("실행 파일", "level3_intermediate/workflow_code_review.py"),
            ("1단계 Discover", "flash_lite로 src/logpulse/*.py 배열 추출"),
            ("2단계 Review", "파일별 flash 에이전트 병렬 리뷰 (HIGH/MED/LOW)"),
            ("주의사항", "일반 python3 직접 실행이 아닌 run_workflow 도구 전용"),
        ],
        font_size=9.8, space_after=4.0,
    )

    add_notes(s15, "자연어로 '파일 30개 다 리뷰해'라고 하면 LLM이 누락하거나 임의 포맷으로 답할 수 있습니다. run_workflow는 Python의 parallel과 JSON Schema를 통해 누락 0%, 파싱 오류 0%의 엔터프라이즈 공정을 구현합니다.")

    # ------------------------------------------------------------------
    # Slide 16: Level 3 Stateful, trajectory, schedule
    # ------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank_layout)
    add_header(s16, "CHAPTER 05 · STATEFUL & AUTOMATION", "[중급] 컨텍스트 유지 리뷰어 · trajectory() · schedule()", "Evaluator-Optimizer 피드백 루프, 과거 에러 마이닝 및 크론/워치독 자동화", 16, total)

    add_image_fit(
        s16,
        DIAG_DIR / "diag_10_stateful_agent_trajectory.png",
        0.55,
        1.40,
        7.55,
        5.50,
        caption="Stateful 리뷰어 · trajectory() 마이닝 · schedule() Cron/Timer",
    )

    add_rect(s16, 8.30, 1.40, 4.48, 2.70, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s16, 8.46, 1.48, 4.16, 0.28, "Lab 3-2: workflow_fix_verify.py 핵심", font_size=11.8, color=TEAL, bold=True)
    add_bullets(
        s16, 8.46, 1.80, 4.16, 2.20,
        [
            ("1. 에러 마이닝", "trajectory(tools=['run_command'])로 직전 실패 출력만 추출"),
            ("2. Turn 1 감사", "reviewer = agent(..., model='pro')로 결함 최대 3건 도출"),
            ("3. Pipeline 제안", "각 결함의 패치 스니펫·테스트 아이디어 생성"),
            ("4. Turn 2 재검증", "동일 reviewer 인스턴스가 일관된 기준으로 최종 승인"),
        ],
        font_size=9.8, space_after=4.5,
    )

    add_rect(s16, 8.30, 4.25, 4.48, 2.65, AMBER_SOFT, AMBER, line_pt=1.0)
    add_textbox(s16, 8.46, 4.33, 4.16, 0.28, "Lab 3-3: schedule 백그라운드 자동화", font_size=11.8, color=AMBER, bold=True)
    add_bullets(
        s16, 8.46, 4.66, 4.16, 2.15,
        [
            ("CronExpression", "'0 9 * * 1-5' 평일 오전 9시 로그 헬스체크 (IsDaemon=True)"),
            ("TimerCondition", "DurationSeconds + TimerCondition='any'로 완료 시 조기 깨우기"),
            ("작업 제어", "manage_task(list/status/kill)로 활성 스케줄 조회 및 종료"),
        ],
        font_size=9.8, space_after=5.0,
    )

    add_notes(s16, "await agent(...)는 일회성이지만, r = agent(...)처럼 변수에 담아 호출하면 여러 턴에 걸쳐 기억을 유지합니다. 이를 통해 1턴에서 버그를 짚은 시니어 리뷰어가 워커의 수정안을 2턴에서 다시 검증하는 구조를 만들 수 있습니다.")

    # ------------------------------------------------------------------
    # Slide 17: Chapter 6 Divider
    # ------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank_layout)
    add_section_divider(
        s17,
        "PART 06 · LEVEL 4 ADVANCED",
        "6장. /swarm 협업,\nPython SDK & 거버넌스",
        "공유 메시지 보드 기반 자율 스웜 팀 운영부터\nPython SDK 프로덕션 통합과 엔터프라이즈 통제까지 다룹니다.",
        [
            ("/swarm 협업 팀", "Coordinator · Specialized Workers · Adversarial Verifier 3각 편대"),
            ("Python SDK 통합", "google-antigravity의 LocalAgentConfig · thoughts/tool_calls 스트리밍"),
            ("엔터프라이즈 거버넌스", "Global/Project 권한, 샌드박스, 모델 티어 가드레일, 감사 로그"),
        ],
        IMG_DIR / "swarm_command_center_visual.png",
        "Swarm Command Center: 공유 보드 · 워커 · 검증자",
        17,
        total,
    )
    add_notes(s17, "마지막 6장에서는 가장 높은 자율성을 갖는 /swarm 모드와, IDE/터미널 바깥의 서비스에 에이전트를 심는 Python SDK, 그리고 운영 거버넌스를 다룹니다.")

    # ------------------------------------------------------------------
    # Slide 18: Level 4 /swarm Architecture & Lab 4-1
    # ------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank_layout)
    add_header(s18, "CHAPTER 06 · SWARM ARCHITECTURE", "[고급] /swarm Shared Message Board & Lab 4-1", "토큰 비용 0 대기 메커니즘, 적대적 검증자(Adversarial Verifier), Land-Before-Kill 수칙", 18, total)

    add_image_fit(
        s18,
        DIAG_DIR / "diag_11_swarm_board_architecture.png",
        0.55,
        1.40,
        7.55,
        5.50,
        caption="/swarm 3각 편대, Shared Append-Only Board, Swarm Board(Alt+S)",
    )

    add_rect(s18, 8.30, 1.40, 4.48, 2.75, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s18, 8.46, 1.48, 4.16, 0.28, "Swarm 고급 제어 메커니즘", font_size=11.8, color=TEXT_DARK, bold=True)
    add_bullets(
        s18, 8.46, 1.80, 4.16, 2.25,
        [
            ("Zero-Token Waiting", "유휴 워커는 비용 0으로 대기, @멘션 시 즉시 기상"),
            ("샤딩 & 분기", "n/tasks로 동종 워커 샤딩, fork로 대화 문맥 복제"),
            ("모델 핫스왑", "쿼터 소진 시 kill 없이 swarm(action='model')으로 교체"),
            ("Swarm Board", "/swarm board 또는 Alt+S로 Live Feed & Graph Replay"),
        ],
        font_size=9.8, space_after=4.5,
    )

    add_rect(s18, 8.30, 4.28, 4.48, 2.62, ROSE_SOFT, ROSE, line_pt=1.0)
    add_textbox(s18, 8.46, 4.36, 4.16, 0.28, "Lab 4-1: LogPulse v0.2 4인 스웜 실습", font_size=11.5, color=ROSE, bold=True)
    add_bullets(
        s18, 8.46, 4.68, 4.16, 2.12,
        [
            ("worker-jsonl (branch)", "JSONL 로그 자동 감지 파서 및 테스트 구현"),
            ("worker-rules (branch)", "연속 401/403 브루트포스 경보 + 마스킹 적용"),
            ("verifier (pro)", "적대적 검증자로 깨진 JSON·회귀 테스트 감사"),
            ("Land First, Kill Later", "메인 병합 및 unittest 통과 후에만 kill 호출"),
        ],
        font_size=9.8, space_after=4.5,
    )

    add_notes(s18, "스웜에서 가장 주의할 점 두 가지는 첫째, 쿼터 한계에 걸렸을 때 워커를 kill하지 말고 model 액션으로 핫스왑하는 것, 둘째, kill을 부르면 격리 브랜치가 삭제되므로 반드시 메인에 병합한 뒤 kill하는 것입니다.")

    # ------------------------------------------------------------------
    # Slide 19: Level 4 Python SDK & Governance
    # ------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank_layout)
    add_header(s19, "CHAPTER 06 · PYTHON SDK & GOVERNANCE", "[고급] Python SDK 통합 & 엔터프라이즈 거버넌스", "google-antigravity SDK 스트리밍과 4대 보안·비용·감사 통제 체계 (Lab 4-2 & 4-3)", 19, total)

    add_image_fit(
        s19,
        DIAG_DIR / "diag_12_sdk_production_pipeline.png",
        0.55,
        1.40,
        7.55,
        5.50,
        caption="Python SDK 프로덕션 통합 파이프라인 & 4대 거버넌스 통제",
    )

    add_rect(s19, 8.30, 1.40, 4.48, 3.05, WHITE, BORDER_GRAY, line_pt=1.0)
    add_textbox(s19, 8.46, 1.48, 4.16, 0.28, "Lab 4-2: sdk_orchestrator.py 설계 포인트", font_size=11.8, color=INDIGO, bold=True)
    add_bullets(
        s19, 8.46, 1.80, 4.16, 2.55,
        [
            ("전처리 압축", "Python 코드로 통계 먼저 계산해 토큰 90%+ 절감"),
            ("Read-Only 기본", "CapabilitiesConfig() 생략 시 쓰기·명령 권한 차단"),
            ("3채널 스트리밍", "tokens, response.thoughts, response.tool_calls 동시 감시"),
            ("Dry-Run 지원", "--dry-run으로 SDK 바이너리 없이도 파이프라인 검증"),
        ],
        font_size=9.8, space_after=5.0,
    )

    add_rect(s19, 8.30, 4.60, 4.48, 2.30, SLATE_DARK, rounded=True)
    add_textbox(s19, 8.46, 4.68, 4.16, 0.28, "프로덕션 거버넌스 4대 원칙 (Lab 4-3)", font_size=11.5, color=CYAN, bold=True)
    add_bullets(
        s19, 8.46, 5.02, 4.16, 1.78,
        [
            ("권한/샌드박스", "Global 보수적 잠금 + BypassSandbox=False 기본"),
            ("비용/감사/HITL", "flash 티어 Fan-out, transcript.jsonl 보존, 배포 전 승인"),
        ],
        font_size=9.8, title_color=WHITE, body_color=RGBColor(0xCB, 0xD5, 0xE1), space_after=6.0,
    )

    add_notes(s19, "sdk_orchestrator.py의 핵심 패턴은 대용량 로그 전체를 LLM에 던지지 않고, 일반 파이썬 코드로 정량 통계를 먼저 뽑아 압축한 뒤 SDK 에이전트에게 진단만 맡기는 것입니다. 지금 바로 --dry-run으로 동작을 확인해 볼 수 있습니다.")

    # ------------------------------------------------------------------
    # Slide 20: Summary & Q&A
    # ------------------------------------------------------------------
    s20 = prs.slides.add_slide(blank_layout)
    set_bg(s20, NAVY_DARK)
    add_rect(s20, 0.0, 0.0, 13.333, 0.09, INDIGO, rounded=False)

    add_rect(s20, 0.65, 0.50, 2.8, 0.30, NAVY_MID, CYAN, line_pt=1.0)
    add_textbox(s20, 0.65, 0.50, 2.8, 0.30, "WORKSHOP WRAP-UP & Q&A", font_size=10.0, color=CYAN, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s20, 0.65, 0.92, 12.0, 0.55, "과정 총정리: 단계별 무기 선택 & 실무 도입 3원칙", font_size=24.0, color=WHITE, bold=True)

    add_table_styled(
        s20,
        0.65,
        1.65,
        12.03,
        2.55,
        ["단계", "핵심 무기 (Primitives)", "언제 사용하는가?"],
        [
            ["Level 1 (기초)", "Plan-Execute, AGENTS.md, SKILL.md, hooks.json", "단일 모듈 개발, 팀 규칙 강제, 반복 장애 대응 Runbook"],
            ["Level 2 (초급)", "invoke_subagent, workspace='branch', 모델 티어링", "독립 관점 병렬 감사, 2~5개 모듈 동시 구현, 컨텍스트 격리"],
            ["Level 3 (중급)", "run_workflow (parallel/pipeline/Schema), schedule", "다수 파일 결정론적 리뷰, Evaluator-Optimizer, 크론 감시"],
            ["Level 4 (고급)", "/swarm (Shared Board + Verifier), Python SDK", "대규모 장시간 병렬 엔지니어링, 사내 CI/CD·웹훅 통합"],
        ],
        [2.1, 4.6, 5.33],
        font_size=10.5,
    )

    principles = [
        ("원칙 1. 단순함에서 시작하라", "단일 에이전트 + 좋은 규칙/스킬로 해결되면 서브에이전트나 스웜을 과잉 도입하지 않습니다."),
        ("원칙 2. 코드와 자율성을 분리하라", "정량 파싱·반복 루프·스키마 검증은 Python 코드로, 판단과 구현은 에이전트에게 맡깁니다."),
        ("원칙 3. 격리와 검증을 내장하라", "쓰기 병렬 작업엔 branch Worktree를, 스웜 최종 관문엔 적대적 검증자를 배치합니다."),
    ]
    for i, (pt, pd) in enumerate(principles):
        px = 0.65 + i * 4.08
        add_rect(s20, px, 4.48, 3.88, 1.55, NAVY_MID, RGBColor(0x38, 0xBD, 0xF8), line_pt=1.0)
        add_textbox(s20, px + 0.16, 4.60, 3.56, 0.30, pt, font_size=12.0, color=CYAN, bold=True)
        add_textbox(s20, px + 0.16, 4.98, 3.56, 0.92, pd, font_size=10.2, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.28)

    add_rect(s20, 0.65, 6.22, 12.03, 0.68, INDIGO, rounded=True)
    add_textbox(
        s20, 0.85, 6.22, 11.63, 0.68,
        "Thank You & Q&A  |  실습 코드 & 전체 교재: github.com/yunchanglee/ochestration_2",
        font_size=14.0, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(s20, 11.4, 7.05, 1.28, 0.30, f"20 / {total}", font_size=9.0, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT, line_spacing=1.05)
    add_notes(s20, "오늘 워크숍을 통해 L1 단일 루프부터 L4 자율 스웜과 SDK 통합까지 전 과정을 살펴보았습니다. 내일 당장 팀에 적용할 때는 AGENTS.md와 SKILL.md 정리(Level 1)부터 시작해 점진적으로 확장해 보시길 권합니다. 질문 받겠습니다.")

    PPT_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    return OUT_PPTX


if __name__ == "__main__":
    out = build_presentation()
    print(f"[OK] PPTX generated: {out} ({out.stat().st_size // 1024} KB)")
