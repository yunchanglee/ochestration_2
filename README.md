# Antigravity Orchestration 실무 마스터 워크숍

**단일 프롬프트에서 자율 멀티에이전트 스웜(Swarm)과 프로덕션 Python SDK까지 — 6~8시간 종일 실무 교육과정**

![Antigravity Orchestration Cover](./assets/images/cover_hero.png)

---

## 1. 과정 개요 및 학습 목표

AI 개발 패러다임은 단일 채팅창에서 코드를 한 줄씩 생성하던 단계(Copilot)를 넘어, **복수의 전문 에이전트가 계획·위임·격리 실행·적대적 검증을 수행하는 오케스트레이션(Orchestration)** 시대로 진입했습니다.

본 워크숍은 실무 개발자가 **Google Antigravity** 플랫폼(CLI `agy`, Antigravity IDE, Antigravity 2.0 App, `run_workflow`, `/swarm`, Python SDK)을 중심으로 에이전트 오케스트레이션의 이론부터 프로덕션 구축까지 단계적으로 체득하도록 설계되었습니다.

### 과정 수료 후 할 수 있는 것
1. **아키텍처 판단력**: 문제 성격에 따라 단일 에이전트(L2), 서브에이전트 위임, 코드 기반 `run_workflow`(L3), 자율 `/swarm`(L4) 중 최적 패턴을 선택할 수 있습니다.
2. **타사 생태계 대비 설계**: Google Antigravity/ADK, Anthropic Claude Code/Agent Teams, OpenAI Codex/Agents SDK, Microsoft Agent Framework/Copilot, LangGraph·CrewAI·Cursor의 장단점을 비교해 팀 아키텍처를 설계할 수 있습니다.
3. **안전한 병렬 개발**: `AGENTS.md`, Progressive Disclosure `SKILL.md`, `hooks.json`, Git Worktree(`workspace="branch"`), 모델 티어링(`flash_lite`~`pro`)을 결합해 충돌과 비용 폭증을 막을 수 있습니다.
4. **프로덕션 통합**: `google-antigravity` Python SDK와 거버넌스 통제 체계를 적용해 CI/CD 및 사내 자동화 파이프라인에 통합할 수 있습니다.

---

## 2. 종일 워크숍 타임테이블 (총 7시간 기준)

| 시간 | 모듈 | 핵심 내용 및 실습 | 교재 파일 |
| :--- | :--- | :--- | :--- |
| **09:30 ~ 10:20 (50분)** | **1장. 개념 및 발전 단계** | 오케스트레이션 필요성, L0→L4 5단계 진화, 6대 설계 패턴 | [01_orchestration_concepts_evolution.md](./docs/01_orchestration_concepts_evolution.md) |
| **10:20 ~ 11:20 (60분)** | **2장. 5대 진영 생태계 비교** | Google·Anthropic·OpenAI·MS·오픈소스 비교, MCP & A2A 표준 | [02_ecosystem_comparison.md](./docs/02_ecosystem_comparison.md) |
| **11:30 ~ 12:30 (60분)** | **3장. [기초] 단일 루프 & Customizations** | Plan-Execute, 샌드박스 정책, Rules/Skills/Hooks + **LogPulse Lab 1** | [03_level1_foundation.md](./docs/03_level1_foundation.md) |
| **13:30 ~ 14:40 (70분)** | **4장. [초급] Subagents & 격리** | 비동기 위임, Reactive Wakeup, `branch` Worktree, 티어링 + **Lab 2** | [04_level2_beginner_subagents.md](./docs/04_level2_beginner_subagents.md) |
| **14:50 ~ 16:00 (70분)** | **5장. [중급] `run_workflow` & 스케줄** | `parallel`/`pipeline`, JSON Schema, Stateful 리뷰어, `schedule` + **Lab 3** | [05_level3_intermediate_workflows.md](./docs/05_level3_intermediate_workflows.md) |
| **16:10 ~ 17:30 (80분)** | **6장. [고급] `/swarm`, SDK & 거버넌스** | Shared Board 스웜, `google-antigravity` SDK, 거버넌스 + **Lab 4** | [06_level4_advanced_swarm_sdk.md](./docs/06_level4_advanced_swarm_sdk.md) |

---

## 3. 사전 환경 준비

실습을 시작하기 전 아래 도구가 준비되어 있는지 확인하세요.

```bash
# 1) Python 3.10+ 및 Git 버전 확인
python3 --version
git --version

# 2) Antigravity CLI 설치 및 버전 확인 (선택: IDE 또는 Antigravity 2.0 App 사용 가능)
agy --help

# 3) 통합 실습 프로젝트(LogPulse) 초기 테스트 실행
cd examples/logpulse
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m logpulse.cli sample_logs/app_sample.log
```

---

## 4. 디렉토리 구조

```text
.
├── README.md                                  # 과정 안내 및 타임테이블 (현재 문서)
├── docs/
│   ├── 01_orchestration_concepts_evolution.md # 1장: 오케스트레이션 개념 및 5단계 진화
│   ├── 02_ecosystem_comparison.md             # 2장: 5대 진영(Google/Anthropic/OpenAI/MS/OSS) 비교
│   ├── 03_level1_foundation.md                # 3장: [기초] 단일 루프, Plan-Execute, Customizations
│   ├── 04_level2_beginner_subagents.md        # 4장: [초급] 서브에이전트, 워크스페이스 격리, 모델 티어링
│   ├── 05_level3_intermediate_workflows.md    # 5장: [중급] run_workflow, JSON Schema, schedule
│   ├── 06_level4_advanced_swarm_sdk.md        # 6장: [고급] /swarm, Python SDK, 프로덕션 거버넌스
│   └── Antigravity_Orchestration_Complete_Guide.md  # 전체 통합 마스터 교재
├── pdf/
│   └── Antigravity_Orchestration_Complete_Guide.pdf # 인쇄 품질 통합 PDF 교재
├── ppt/
│   └── Antigravity_Orchestration_Workshop.pptx      # 발표용 20슬라이드 PPTX 자료
├── assets/
│   ├── images/                                # AI 생성 개념 인포그래픽 (5종)
│   └── diagrams/                              # 고해상도 정밀 기술 다이어그램 (12종)
├── scripts/                                   # 다이어그램·PDF·PPTX 자동 빌드 스크립트
└── examples/
    └── logpulse/                              # 기초→고급 점진 확장 실습 미니 프로젝트
```
