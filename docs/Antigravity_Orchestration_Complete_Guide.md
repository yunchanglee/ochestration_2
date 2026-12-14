# Antigravity Orchestration 실무 마스터 가이드

> **과정 유형**: 종일 실무 워크숍 (6~8시간) · **실습 환경**: `agy` CLI / Antigravity IDE · 2.0 App / Python SDK · **통합 실습 프로젝트**: `examples/logpulse`

![Antigravity Orchestration Cover](../assets/images/cover_hero.png)

---

## 전체 목차

- [1장. AI 오케스트레이션의 개념 및 발전 단계](./01_orchestration_concepts_evolution.md)
- [2장. 각 모델별·타사 오케스트레이션 현황 (5대 진영 종합 비교)](./02_ecosystem_comparison.md)
- [3장. [기초] 단일 에이전트 루프, Plan-Execute, Customizations](./03_level1_foundation.md)
- [4장. [초급] 서브에이전트 위임, 워크스페이스 격리, 모델 티어링](./04_level2_beginner_subagents.md)
- [5장. [중급] 코드 기반 동적 오케스트레이션 run_workflow & 스케줄링](./05_level3_intermediate_workflows.md)
- [6장. [고급] /swarm 멀티 워커 협업, Python SDK 통합, 프로덕션 거버넌스](./06_level4_advanced_swarm_sdk.md)

---

# 1장. AI 오케스트레이션의 개념 및 발전 단계

> **학습 목표**
> - 단일 LLM 프롬프트와 단일 에이전트 루프가 실무 규모에서 한계에 부딪히는 4가지 구조적 원인을 설명할 수 있다.
> - AI 오케스트레이션의 L0~L4 5단계 진화 과정과 각 단계의 트레이드오프를 이해한다.
> - 실무 문제에 맞는 6가지 핵심 오케스트레이션 설계 패턴을 선택할 수 있다.

---

## 1.1 왜 오케스트레이션(Orchestration)이 필요한가?

초기 LLM 활용은 "프롬프트 한 줄을 잘 쓰면 AI가 알아서 답한다"는 단일 턴(Single-Turn) 모델에 의존했습니다. 그러나 실제 엔터프라이즈 소프트웨어 개발, 대규모 코드베이스 리팩토링, 장애 로그 분석, 보안 감사와 같은 복합 과업을 단일 대화 창에 몰아넣으면 다음과 같은 구조적 붕괴가 발생합니다.

![단일 에이전트 컨텍스트 포화 vs 오케스트레이션 컨텍스트 격리](../assets/diagrams/diag_02_orchestration_vs_single.png)

### 단일 에이전트 병목의 4가지 원인

1. **컨텍스트 부패 (Context Rot)**
   - 수천 줄의 `grep` 검색 결과, 컴파일 에러 스택 트레이스, 실패한 테스트 재시도 로그가 하나의 컨텍스트 창에 계속 누적되면, 모델은 입력 토큰이 길어질수록(Long Context) 초기 시스템 지침(`AGENTS.md`, 코딩 규칙)을 망각하거나 중간 세부사항을 놓치는 "Lost in the Middle" 현상을 겪습니다.
2. **도구 혼란 (Tool Confusion)**
   - 단일 에이전트에게 파일 편집, Git 제어, DB 조회, 브라우저 자동화, Slack 알림 등 30~50개 이상의 도구를 동시에 쥐여주면, 모델이 유사한 스키마의 도구를 잘못 선택하거나 불필요한 도구 호출 루프에 빠질 확률이 급격히 올라갑니다.
3. **직렬 지연 (Sequential Latency Bottleneck)**
   - 예컨대 20개의 마이크로서비스 파일에 대해 보안 감사·테스트 작성·리팩토링을 수행할 때, 단일 에이전트는 1번 파일부터 20번 파일까지 **직렬(Serial)**로 하나씩 처리해야 합니다. 병렬화할 수 있는 독립 작업이 수십 분의 대기 시간으로 변합니다.
4. **비용-성능 비효율 (Uniform Model Cost)**
   - 단순한 파일 경로 수집이나 포맷 변환 작업까지 최고가·고지연 추론 모델(Frontier Pro/Reasoning 모델)로 처리하게 되어 토큰 비용과 응답 지연이 불필요하게 폭증합니다.

> **핵심 정의 — AI 오케스트레이션(AI Orchestration)이란?**
> 복잡한 목표를 달성하기 위해 **다수의 에이전트·도구·메모리·실행 경계(Sandbox/Worktree)를 역할과 제어 흐름에 맞게 분해·조율·검증·통합하는 시스템 아키텍처**입니다. 핵심은 "에이전트 수를 늘리는 것"이 아니라 **"깨끗한 컨텍스트 격리(Context Isolation)와 역할별 최적 제어"**에 있습니다.

---

## 1.2 AI 오케스트레이션 5단계 발전 로드맵 (L0 → L4)

AI 엔지니어링의 발전사는 모델의 지능 향상과 발맞춰 **사람이 제어하는 코드 중심 파이프라인**과 **모델이 스스로 판단하는 자율 루프**가 결합하며 5단계로 진화해 왔습니다.

![AI 오케스트레이션 5단계 진화 비주얼](../assets/images/evolution_timeline_visual.png)

![AI 오케스트레이션 5단계 진화 로드맵 및 2D 포지셔닝](../assets/diagrams/diag_01_evolution_5stages.png)

### L0: 단발 프롬프팅 (Zero-Shot / Chat)
- **특징**: 사용자 입력 1회 → 모델 응답 1회. 외부 도구나 상태 저장소 없이 모델의 사전 학습 지식에만 의존합니다.
- **한계**: 최신 코드베이스를 직접 읽거나 테스트를 실행해 자기 검증(Self-Verification)을 할 수 없습니다.

### L1: 결정론적 체인 & RAG (Prompt Chaining)
- **특징**: 개발자가 Python 코드로 `검색(RAG) → 요약 → 포맷 변환` 순서를 고정(Hard-coded)하여 LLM API를 연쇄 호출합니다.
- **장점**: 실행 경로가 100% 예측 가능하고 디버깅이 쉽습니다.
- **한계**: 중간에 예외 상황(예: 테스트 실패, 검색 결과 부족)이 발생했을 때 동적으로 경로를 수정하거나 재시도 전략을 바꾸지 못합니다.

### L2: 단일 에이전트 루프 (ReAct / Tool Use)
- **특징**: 모델이 `Thought(추론) → Action(도구 호출) → Observation(결과 관찰)` 루프를 스스로 반복하며 목표에 도달합니다. Antigravity의 기본 대화 모드와 Plan-Execute 모드가 여기에 해당합니다.
- **장점**: 파일 읽기, 터미널 명령 실행, 테스트 오류 수정 등 동적인 탐색과 자가 치유가 가능합니다.
- **한계**: 작업 규모가 커지면 앞서 살펴본 Context Rot과 직렬 지연 문제에 직면합니다.

### L3: 코드 기반 구조화 워크플로우 & 서브에이전트 (Workflows & Subagents)
- **특징**: **결정론적 제어 흐름(코드)**과 **자율 에이전트(노드)**를 결합한 하이브리드 아키텍처입니다. Antigravity의 `invoke_subagent` 및 `run_workflow`(`phase`, `parallel`, `pipeline`, JSON `schema`), 오픈소스 진영의 LangGraph가 이 단계의 주류입니다.
- **장점**:
  - 대량 탐색/노이즈는 서브에이전트의 **격리된 컨텍스트 창**에서 처리하고 요약만 부모에게 반환합니다.
  - 반복문(`parallel`), 순차 파이프라인(`pipeline`), 엄격한 JSON 스키마 출력 검증으로 엔터프라이즈급 재현성을 확보합니다.

### L4: 자율 멀티에이전트 스웜 & 프로토콜 협업 (Swarms & A2A)
- **특징**: 고추론 **코디네이터(Coordinator)**, 독립 Git Worktree에서 동시 작업하는 **전문 워커(Specialized Workers)**, 그리고 결과를 공격적으로 감사하는 **적대적 검증자(Adversarial Verifier)**가 **공유 메시지 보드(Shared Append-Only Board)** 위에서 동적으로 협업합니다.
- **장점**: 요구사항의 경계가 모호하거나, 프론트엔드·백엔드·테스트·인프라가 얽힌 대규모 장시간(Long-Horizon) 엔지니어링 과업을 사람 팀처럼 병렬 수행합니다.

---

## 1.3 실무 오케스트레이션 6대 핵심 설계 패턴

현업에서 에이전트 시스템을 설계할 때는 아래 6가지 표준 패턴을 조합해 사용합니다.

| 패턴명 | 구조 및 동작 방식 | 적합한 실무 사례 | Antigravity 대응 기능 |
| :--- | :--- | :--- | :--- |
| **1. Prompt Chaining** | A 단계 출력을 검증 게이트를 거쳐 B 단계 입력으로 전달 | 스펙 문서 작성 → API 스켈레톤 생성 → 테스트 작성 | Plan Mode + 단계별 `update_steps` |
| **2. Routing (의도 분기)** | 분류기 에이전트가 요청 성격을 파악해 전문 에이전트로 라우팅 | 보안 문의 / 성능 이슈 / 일반 질의 분기 | Custom Skills (`SKILL.md`) 자동 선택 / OpenAI `Handoffs` |
| **3. Parallelization (Fan-out / Fan-in)** | 독립 입력 리스트를 여러 에이전트에게 동시 분산 후 결과 집계 | 50개 소스 파일 동시 코드 리뷰, 다중 관점 감사 | `run_workflow`의 `parallel(items, fn)` |
| **4. Orchestrator-Workers** | 중앙 매니저가 작업량을 동적으로 쪼개 워커에게 위임하고 통합 | 대규모 모노레포 리팩토링, 다중 모듈 동시 구현 | `invoke_subagent` (`workspace="branch"`) |
| **5. Evaluator-Optimizer** | 생성자(Worker)와 평가자(Reviewer)가 통과 기준까지 반복 피드백 | 단위 테스트 통과 루프, 정적 분석 0건 달성 | Stateful `reviewer = agent(...)` 다중 턴 루프 |
| **6. Shared-Board Swarm** | 코디네이터·워커·적대적 검증자가 메시지 보드로 비동기 자율 협업 | 신규 서비스 풀스택 구축, 대규모 마이그레이션 | `/swarm` (`add`, `status`, `model`, `kill`) |

---

## 1.4 의사결정 프레임워크: 결정론 vs 자율성

실무에서 가장 흔한 실수는 **"간단한 작업에 과도한 멀티에이전트 스웜을 도입해 비용과 변동성만 키우는 것"**입니다. 다음 4가지 기준으로 적정 단계를 선택하세요.

```text
[질문 1] 단일 파일/단일 모듈 수정이며 컨텍스트가 50k 토큰 이내로 유지되는가?
   └─ YES → L2 단일 에이전트 (Plan-Execute + Custom Rules/Skills)로 충분

[질문 2] 실행 순서와 입출력 스키마가 명확하고(예: 모든 파일 순회 리뷰), 재현성이 최우선인가?
   └─ YES → L3 코드 기반 워크플로우 (`run_workflow` + `parallel` + JSON `schema`)

[질문 3] 메인 대화를 깔끔하게 유지하면서 2~5개의 독립된 탐색·구현을 병렬 위임하고 싶은가?
   └─ YES → L3 서브에이전트 (`invoke_subagent` + `workspace="branch"`)

[질문 4] 작업 범위가 유동적이고 워커 간 상호 조율, 적대적 검증, 장시간 모니터링이 필요한가?
   └─ YES → L4 자율 스웜 (`/swarm` + Shared Message Board + Adversarial Verifier)
```

---

## 1.5 핵심 요약 및 체크포인트

1. 오케스트레이션은 단일 에이전트의 **Context Rot, Tool Confusion, 직렬 병목, 단일 모델 과금**을 해결하기 위한 필수 아키텍처입니다.
2. 모든 작업에 L4 스웜을 적용하지 않습니다. **예측 가능한 반복 공정은 L3(`run_workflow`), 유연한 병렬 위임은 Subagents, 동적 다학제 과업은 L4(`/swarm`)**가 최적입니다.
3. 다음 장에서는 Google Antigravity를 포함해 Anthropic, OpenAI, Microsoft, 오픈소스 진영이 이러한 오케스트레이션 문제를 각자 어떤 철학과 도구로 해결하고 있는지 5대 진영을 심층 비교합니다.

---

# 2장. 각 모델별·타사 오케스트레이션 현황 (5대 진영 종합 비교)

> **학습 목표**
> - 2026년 기준 5대 주요 AI 진영(Google, Anthropic, OpenAI, Microsoft/GitHub, 오픈소스·IDE)의 오케스트레이션 아키텍처와 핵심 SDK/CLI를 비교 설명할 수 있다.
> - 개방형 표준 프로토콜인 **MCP(Agent-to-Tool)**와 **A2A(Agent-to-Agent)**의 역할 분담을 이해한다.
> - 프로젝트 성격과 조직 인프라에 따라 어떤 플랫폼과 프레임워크를 선택해야 하는지 기술적 근거를 제시할 수 있다.

---

## 2.1 2026년 멀티에이전트 생태계 지형도

과거에는 프롬프트 래퍼(Wrapper) 라이브러리가 주류였으나, 현재 주요 모델 공급사와 엔터프라이즈 진영은 **1) 전용 코딩 에이전트 런타임(CLI/IDE)**과 **2) 프로그래밍 가능한 Agent SDK**, 그리고 **3) 개방형 상호운용 프로토콜(MCP·A2A)**의 3축으로 재편되었습니다.

![5대 AI 플랫폼과 개방형 표준 프로토콜 생태계](../assets/images/ecosystem_landscape_visual.png)

![2026 표준 멀티에이전트 아키텍처 4계층 스택](../assets/diagrams/diag_04_mcp_a2a_stack.png)

---

## 2.2 진영별 심층 분석

### 진영 1. Google — Antigravity · ADK · A2A

Google은 개발자 워크플로우 전체를 아우르는 **Antigravity 플랫폼**과 엔터프라이즈 백엔드 구축용 **ADK(Agent Development Kit)**, 그리고 에이전트 간 통신 표준인 **A2A(Agent-to-Agent) 프로토콜**을 통해 수직·수평 생태계를 구축했습니다.

- **4대 Surface 일체화**: 터미널 중심의 **Antigravity CLI(`agy`)**, VS Code 기반 AI-First **Antigravity IDE**, 병렬 데스크톱 관제 센터 **Antigravity 2.0 App**, 그리고 파이프라인 내장용 **Python SDK(`google-antigravity`)**가 동일한 에이전트 엔진과 커스터마이징(`.agents/`)을 공유합니다.
- **계층형 오케스트레이션 스펙트럼**:
  - **Plan-Execute 분리**: 고추론 Planning Model이 계획을 수립하고 Execution Model이 실행하며, 문제 발생 시 `enter_plan_mode`로 복귀합니다.
  - **Subagents (`invoke_subagent`)**: `inherit`, `share`, `branch`(Git Worktree) 격리와 `flash_lite`~`pro` 모델 티어링, Reactive Wakeup(무폴링 비동기 깨우기)을 네이티브 지원합니다.
  - **`run_workflow`**: Python 기반 `phase`, `parallel`, `pipeline`, `trajectory`, JSON `schema` 검증으로 결정론적 팬아웃/집계를 수행합니다.
  - **`/swarm` & Swarm Board**: Shared Append-Only Message Board 위에서 Coordinator · Specialized Workers · Adversarial Verifier가 협업하며, `waiting` 상태에서는 토큰 비용이 0입니다. Swarm UI(`/swarm board`, `Alt+S`)로 Live Feed와 Graph Replay를 제공합니다.
- **Google ADK & A2A**: 서버사이드 멀티에이전트 서비스 구축 시 ADK로 계층적 에이전트를 구성하고, A2A 표준으로 타사 에이전트(LangGraph, MS Agent 등)와 태스크를 주고받습니다.

---

### 진영 2. Anthropic — Claude Code · Subagents · Agent Teams · Agent SDK

Anthropic은 **터미널 기반 개발자 경험(Claude Code)**과 **도구 표준화(MCP)**에서 강력한 영향력을 발휘하고 있으며, 컨텍스트 오염 방지에 특화된 경량 격리 아키텍처를 채택하고 있습니다.

- **Claude Code Subagents (`.claude/agents/`)**:
  - YAML frontmatter가 포함된 Markdown 파일로 서브에이전트를 정의합니다.
  - **엄격한 컨텍스트 격리와 권한 샌드박싱**: 방대한 터미널 출력과 검색 결과는 서브에이전트의 새 컨텍스트 창 안에만 가두고 요약문만 반환합니다. 예컨대 리뷰어 서브에이전트에 `Read`와 `Grep` 권한만 부여하고 파일 수정 권한을 박탈할 수 있으며, 저비용 모델(Haiku 등)로 라우팅할 수 있습니다.
- **Agent Teams (실험적 다중 팀 협업)**:
  - `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` 플래그로 활성화하며, 중앙 리드(Lead) 인스턴스가 다수의 독립 팀원 세션을 동적으로 생성합니다.
  - `.claude/teams/` 및 `.claude/tasks/` 디렉토리의 **공유 태스크 목록과 파일 락킹(File Locking)**을 이용해 경쟁 상태(Race Condition)를 방지합니다.
  - `tmux` 또는 `iTerm2`의 **Split Panes** 모드를 지원해 개발자가 터미널 화면을 분할하여 각 팀원의 작업 과정을 실시간으로 나란히 관전할 수 있습니다.
- **Claude Agent SDK & Managed Agents**:
  - Claude Code의 에이전트 루프를 Python/TypeScript 애플리케이션에 직접 임베딩하는 SDK와, Anthropic 인프라 위에서 샌드박싱·세션을 관리해 주는 Managed Agents를 제공합니다.
- **MCP (Model Context Protocol)**: 파일시스템, DB, 사내 API를 에이전트와 연결하는 사실상의 업계 표준(USB-C 규격)을 창시하고 주도했습니다.

---

### 진영 3. OpenAI — Codex · OpenAI Agents SDK

OpenAI는 **대화형 제어권 이관(Handoffs)**과 **매니저-도구 위임(Agents as Tools)**이라는 두 가지 명쾌한 추상화로 멀티에이전트 오케스트레이션을 정의합니다.

- **두 가지 핵심 패턴**:
  1. **Handoffs (`handoff()`)**: 현재 에이전트가 요청이 자신의 전문 영역을 벗어난다고 판단하면, LLM에 노출된 특수 함수(예: `transfer_to_refund_agent`)를 호출해 **대화 제어권과 컨텍스트 전체를 전문가 에이전트에게 완전히 넘깁니다**. 이후 사용자와의 멀티턴 응답은 넘겨받은 전문가 에이전트가 주도합니다.
  2. **Agents as Tools (`agent.asTool()`)**: 중앙 매니저/오케스트레이터 에이전트가 최종 답변 주도권을 잃지 않고, 전문 에이전트를 마치 일반 함수/도구처럼 호출해 결과만 받아 종합합니다.
- **프로덕션 제어 장치**:
  - **Context / History Filtering**: Handoff 시 방대한 이전 대화 내역을 그대로 넘겨 토큰을 낭비하지 않도록 중간 히스토리를 필터링하거나 상태 변수만 전달합니다.
  - **`on_handoff` 라이프사이클 훅 & Guardrails**: 제어권 전환 시점에 인증 토큰 검증, 감사 로그 기록, 입출력 가드레일(PII·정책 위반 차단)을 인터셉트합니다.
- **Codex CLI / App**: 개발자 로컬 및 클라우드 샌드박스에서 자율 코딩 태스크를 병렬 수행하고 PR을 생성하는 코딩 에이전트 표면으로 진화했습니다.

---

### 진영 4. Microsoft / GitHub — Microsoft Agent Framework · Copilot Coding Agent

Microsoft는 파편화되어 있던 자체 에이전트 프레임워크들을 하나로 통합하고, 전 세계 개발자가 사용하는 GitHub 생태계에 비동기 코딩 에이전트를 깊숙이 통합했습니다.

- **Microsoft Agent Framework (AutoGen + Semantic Kernel 통합)**:
  - 동적 멀티에이전트 대화 패턴에 강점이 있던 **AutoGen**과 엔터프라이즈 결정론적 플러그인/비즈니스 워크플로우에 강점이 있던 **Semantic Kernel**을 단일 프레임워크(Python & .NET 지원)로 통합했습니다.
  - **Azure Container Apps & Microsoft Foundry**와 결합해 엔터프라이즈 인증, RBAC, 컨테이너 격리 스케일링을 기본 제공합니다.
- **GitHub Copilot Coding Agent & Copilot SDK**:
  - GitHub 이슈를 할당(Assign)하면 백그라운드 클라우드 환경에서 자율적으로 코드를 탐색·수정·테스트하고 Draft Pull Request를 생성하는 **비동기 코딩 에이전트**로 발전했습니다.
  - **GitHub Copilot SDK**를 통해 개발자가 사내 CI/CD나 자동화 파이프라인 내부에 Copilot 기반 코딩 에이전트를 프로그래밍 방식으로 삽입할 수 있습니다.

---

### 진영 5. 오픈소스 & AI-Native IDE — LangGraph · CrewAI · Cursor

특정 LLM 벤더에 종속되지 않으려는(Vendor-Neutral) 팀과 실시간 편집기 중심의 개발 워크플로우를 선호하는 진영에서는 오픈소스 프레임워크와 AI-Native IDE가 강력한 표준으로 자리 잡았습니다.

- **LangGraph (상태 기반 유향 그래프 오케스트레이션)**:
  - 워크플로우를 **노드(Node)·엣지(Edge)·공유 상태(State)**의 유향 그래프(State Machine)로 모델링합니다.
  - **DB Checkpointing (Postgres/SQLite)**을 네이티브 지원해, 장시간 실행 중 중단된 지점부터 재개(Time-Travel Debugging)하거나 **Human-in-the-Loop(HITL)** 승인 대기 후 다시 실행하는 내결함성(Durability)이 독보적입니다.
- **CrewAI (역할 기반 팀 & Flows)**:
  - Role·Goal·Backstory를 부여한 에이전트들의 협업(`Crews`)을 직관적으로 설계해 빠른 프로토타이핑에 강점이 있습니다.
  - 결정론적 상태 분기가 부족했던 초기 한계를 **CrewAI Flows**로 보완하여, 상위 코드 흐름과 하위 자율 크루를 결합하는 하이브리드 구조를 제공합니다.
- **Cursor (AI-Native IDE & Parallel Worktrees)**:
  - 코드베이스 전체 인덱싱을 기반으로 한 다중 파일 편집, Composer/Agent 모드, 백그라운드 에이전트 및 **Git Worktree 병렬 실행**을 IDE 내부에 통합하여 로컬 개발자의 생산성을 극대화합니다.

---

## 2.3 5대 진영 핵심 역량 종합 비교

![2026 5대 AI 진영 오케스트레이션 역량 비교 매트릭스](../assets/diagrams/diag_03_5camps_radar_matrix.png)

| 비교 항목 | Google Antigravity / ADK | Anthropic Claude Code / SDK | OpenAI Codex / Agents SDK | MS Agent Framework / Copilot | LangGraph · CrewAI · Cursor |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **주요 접점(Surface)** | `agy` CLI · IDE · 2.0 App · Python SDK | CLI · IDE · Agent SDK · Managed Agents | Codex CLI/App · Python/TS Agents SDK | MS Agent(Py/.NET) · GitHub Copilot | Python/TS 라이브러리 · Cursor IDE |
| **핵심 오케스트레이션 추상화** | Plan-Execute, Subagents, `run_workflow`, `/swarm` | Subagents(`.claude/agents`), Agent Teams | `Handoffs` vs `Agents as Tools` | AutoGen(동적)+SK(결정론) 통합 그래프 | State Graph(LangGraph), Flows(CrewAI) |
| **병렬 충돌 방지(격리)** | 네이티브 `branch`(Git Worktree) / `share` | `.claude/tasks` 파일 락킹 · `tmux` 분할 | 코드 레벨 Async 실행 · History 필터링 | 클라우드 PR 브랜치 격리 · Azure 컨테이너 | Cursor Worktrees / LangGraph 스레드 격리 |
| **상태 영속성 & 감사** | `trajectory()`, `transcript.jsonl`, Swarm Replay | 로컬 세션 로그 및 태스크 상태 파일 | `Runner` 상태 추적, `on_handoff` 훅 | Azure Foundry 텔레메트리, GitHub PR 이력 | Postgres/SQLite Checkpointing(최강) |
| **표준 프로토콜** | **A2A 주도** + MCP 네이티브 | **MCP 창시** + 네이티브 지원 | MCP 지원 + Responses API 중심 | MCP + A2A 상호운용 지원 | MCP 어댑터 + A2A 브리지 지원 |
| **최적 도입 시나리오** | CLI/IDE/App/SDK 통합 개발 자동화 및 스웜 협업 | 터미널 중심 엔지니어링 & 엄격한 컨텍스트 격리 | 고객 응대/라우팅 중심 대화형 멀티에이전트 | Azure/.NET 기업 환경 & GitHub 이슈→PR 자동화 | 벤더 중립 멀티모델 서비스 & 장기 실행 상태 머신 |

---

## 2.4 Antigravity만의 차별적 포지셔닝

타사 플랫폼과 비교했을 때 Google Antigravity가 실무 개발자 워크숍에서 갖는 4가지 핵심 강점은 다음과 같습니다.

1. **단일 컨셉에서 L4 스웜까지 일관된 사다리(Unified Progression)**: 같은 프로젝트(`.agents/` 규칙과 스킬) 위에서 단일 루프 → 서브에이전트 → 코드형 `run_workflow` → `/swarm` → Python SDK까지 도구를 갈아타지 않고 점진적으로 확장할 수 있습니다.
2. **네이티브 `run_workflow` 코드 프리미티브**: 별도의 외부 그래프 프레임워크를 설치하지 않아도 `phase()`, `parallel()`, `pipeline()`, `trajectory()`, JSON `schema` 계약을 Python 문법으로 즉시 실행할 수 있습니다.
3. **비용-안전성 통합 설계**: `waiting` 상태의 스웜 워커는 토큰 소모가 0이며, `flash_lite`~`pro` 모델 티어링과 `branch` Git Worktree 격리, 4단계 샌드박스 정책이 엔진 레벨에 내장되어 있습니다.
4. **Swarm Board 관측성**: 멀티에이전트가 블랙박스로 동작하지 않도록 `/swarm board`(`Alt+S`)를 통해 메시지 피드, 워커 상태, 타임라인 그래프 리플레이를 즉시 시각화합니다.

---

## 2.5 핵심 요약 및 체크포인트

1. 2026년 오케스트레이션 생태계는 **MCP(도구 연결)**와 **A2A(에이전트 간 협업)**라는 개방형 프로토콜 위에서 수렴하고 있습니다.
2. OpenAI는 `Handoffs/Agents as Tools`, Anthropic은 `Subagents/Agent Teams`, LangGraph는 `Checkpointed State Graph`, Antigravity는 **`Plan-Execute + Subagents + run_workflow + /swarm` 통합 풀스택**에 강점이 있습니다.
3. 다음 3장부터는 통합 실습 프로젝트 **`LogPulse`**를 이용해 기초(Level 1)부터 고급(Level 4)까지 직접 손으로 따라하며 오케스트레이션을 체득합니다.

---

# 3장. [기초] 단일 에이전트 루프, Plan-Execute, Customizations

> **학습 목표**
> - Antigravity 4대 Surface(`agy` CLI, IDE, 2.0 App, Python SDK)의 역할과 공통 엔진 구조를 이해한다.
> - Planning Model과 Execution Model의 2단계 협동(Plan-Execute-Verify) 및 권한/샌드박스 정책을 실무에 맞게 설정할 수 있다.
> - Customizations 5대 축(Rules, Skills, Hooks, Plugins, MCP)과 Progressive Disclosure로 컨텍스트 오염 없이 규칙과 절차를 주입할 수 있다.
> - **실습(LogPulse Lab 1)**: `LogPulse` 프로젝트에 `AGENTS.md`, Python 스타일 규칙, `log-triage` 스킬, `hooks.json`을 적용해 기초 오케스트레이션을 완주한다.

---

## 3.1 점진 확장 실습 프로젝트 소개: LogPulse

3장부터 6장까지는 하나의 실무형 Python 미니 프로젝트 **`LogPulse`**(`examples/logpulse/`)를 기초 → 초급 → 중급 → 고급 단계로 점진 확장하며 실습합니다.

![LogPulse 4단계 점진 확장 실습 아키텍처](../assets/images/progressive_project_visual.png)

### LogPulse 프로젝트 구조 및 초기 동작 확인

`LogPulse`는 마이크로서비스 로그(`app_sample.log`)를 파싱하여 오류율, 평균/P95 지연 시간, 느린 요청, 심각 에러를 리포트하는 경량 CLI 도구입니다. 먼저 터미널에서 현재 프로젝트 상태를 확인합니다.

```bash
cd examples/logpulse

# 단위 테스트 실행 (초기 4개 테스트 통과 확인)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 샘플 로그 분석 실행
PYTHONPATH=src python3 -m logpulse.cli sample_logs/app_sample.log --slow-ms 1000
```

**예상 출력 (요약):**
```text
Ran 4 tests in 0.001s
OK
=== LogPulse Analysis Summary ===
Total valid entries : 21
Malformed lines     : 1
Error rate          : 28.57%
Latency (avg / p95) : 794.67 ms / 3100.0 ms
...
```

---

## 3.2 Antigravity 4대 Surface와 단일 에이전트 루프

Antigravity는 개발자의 작업 스타일에 따라 4가지 표면(Surface)을 제공하지만, 모두 동일한 에이전트 런타임·권한 모델·커스터마이징 규칙(`.agents/`)을 공유합니다.

| Surface | 실행 방법 | 주 용도 및 특징 |
| :--- | :--- | :--- |
| **Antigravity CLI (`agy`)** | 터미널에서 `agy` 실행 | 경량 TUI, 빠른 명령·스크립트 연동, `/help`, `/plan`, `/swarm` 등 슬래시 커맨드 |
| **Antigravity IDE** | Standalone AI-First IDE | Antigravity Tab(자동완성/Supercomplete), Inline(`Ctrl+I`/`⌘+I`), Sidebar Chat, Visual Diff Overlays |
| **Antigravity 2.0 App** | 데스크톱 Electron 앱 | 멀티 프로젝트 관리, Chat Canvas(`@` 멘션·이미지), Scheduled Tasks, Swarm Board(`Alt+S`) |
| **Python SDK** | `pip install google-antigravity` | CI/CD·백엔드 서비스에 에이전트 루프(`Agent`, `LocalAgentConfig`) 프로그래밍 통합 |

### Plan-Execute-Verify 2단계 아키텍처

기초 단계에서 가장 먼저 익혀야 할 오케스트레이션 습관은 **계획(Plan)과 실행(Execute)의 분리**입니다.

![Antigravity 단일 에이전트 루프 & Plan-Execute-Verify 전환 구조](../assets/diagrams/diag_05_agy_loop_plan_execute.png)

1. **Phase 1 — Planning Model (`/plan`)**: 고성능 추론 모델이 코드베이스를 읽기 전용으로 탐색하고, 아키텍처 가정·변경 대상 파일·검증(Verification) 방법·재계획 조건(`Re-plan if`)을 설계합니다.
2. **Phase 2 — Execution Model (ReAct Loop)**: 계획이 확정(`exit_plan_mode`)되면 빠른 실행 모델로 전환되어 `Thought → Tool Call → Observation` 루프를 돌며 `update_steps`로 진행 상황을 실시간 보고합니다.
3. **Hand-back 규칙 (`enter_plan_mode`)**: 실행 중 **검증이 2회 연속 실패**하거나 계획이 가정한 파일/동작이 실제와 다르면, 실행 모델은 무리하게 3차 추측을 하지 않고 `enter_plan_mode()`를 호출해 Planning Model에게 상황을 반납합니다.

### 실행 안전장치: 4단계 Tool Execution Policy & Sandbox

| 정책 이름 | 동작 방식 | 권장 환경 |
| :--- | :--- | :--- |
| `always-proceed` | 모든 터미널 명령을 승인 없이 자동 실행 | 일회성 격리 컨테이너(로컬 실무 비권장) |
| `proceed-in-sandbox` | **워크스페이스 및 `/tmp` 내부 작업은 자동 실행**, 네트워크·외부 파일은 차단 | **일상 실무 개발 기본 권장값** |
| `request-review` | 터미널 명령 실행마다 사용자에게 수동 승인 요청 | 민감한 운영 스크립트·프로덕션 설정 편집 |
| `strict` | 읽기 전용 위주 엄격 통제 | 보안 감사·신규 코드베이스 탐색 |

> **설정 위치**: CLI 전역 설정은 `~/.gemini/antigravity-cli/settings.json`에서 관리하며, Antigravity 2.0 App에서는 Global Settings 위에 **Project-Level Settings**를 덮어써 프로젝트별로 샌드박스/인터넷/파일 접근 정책을 다르게 적용할 수 있습니다.

---

## 3.3 Customizations 5대 축과 Progressive Disclosure

단일 에이전트에게 매번 "우리 팀은 타입 힌트를 써야 하고, 테스트는 unittest로 돌려야 해"라고 반복 입력하는 것은 비효율적입니다. Antigravity의 Customizations 시스템은 **지속적 규칙과 절차적 노하우를 코드와 함께 버전 관리(Git)**하게 해줍니다.

![Antigravity Customizations 5대 축과 로딩 우선순위](../assets/diagrams/diag_06_customizations_precedence.png)

### 1) Rules (`AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md`)
- 프로젝트의 코딩 스타일, 금지 API, 필수 검증 명령을 강제합니다.
- `trigger: always_on` 규칙은 매 대화 시작 시 무조건 주입되고, `trigger: model_decision` 규칙은 맥락이 맞을 때만 활성화됩니다.

### 2) Skills (`.agents/skills/<name>/SKILL.md`) — Progressive Disclosure
- **왜 스킬을 쓰나요?** 모든 장애 대응 매뉴얼과 배포 절차를 `AGENTS.md`에 넣으면 컨텍스트 창이 금세 포화(Context Rot)됩니다.
- **Progressive Disclosure(점진적 공개) 동작**: Antigravity는 초기 대화 시 모든 스킬의 **`name`과 `description`(YAML frontmatter)만** 최소 토큰으로 로드합니다. 사용자가 해당 작업(예: "로그 장애 분석해줘")을 요청해 스킬이 매칭될 때 비로소 전체 `SKILL.md` 본문을 읽어 컨텍스트에 적재합니다.

### 3) Hooks (`.agents/hooks.json`)
- 에이전트의 도구 실행 전(`PreToolUse`)이나 실행 후(`PostToolUse`)에 셸/파이썬 스크립트를 결정론적으로 자동 실행합니다.
- 예: 위험한 명령(`rm -rf`)을 사전에 `exit(2)`로 차단하거나, Python 파일 수정 직후 자동으로 `python3 -m compileall -q src/` 구문 검사를 수행합니다.

### 4) Plugins (`plugin.json`) & 5) MCP (`mcp_config.json`)
- **Plugins**: 관련된 Rules + Skills + MCP 설정을 하나의 패키지로 묶어 팀원이나 마켓플레이스에 배포합니다.
- **MCP**: 외부 데이터베이스, Jira, Slack, 사내 모니터링 API를 표준 스키마로 에이전트에 연결합니다.

---

## 3.4 따라하기 실습: LogPulse Lab 1 (기초)

이제 `examples/logpulse` 디렉토리에서 4단계 기초 실습을 순서대로 진행합니다.

### Lab 1-1. Plan Mode 기반 코드 진단 및 리팩토링

1. 터미널에서 `examples/logpulse`로 이동해 Antigravity CLI(`agy`)를 실행합니다(또는 Antigravity IDE/2.0에서 `examples/logpulse` 폴더를 워크스페이스로 엽니다).
   ```bash
   cd examples/logpulse
   agy
   ```
2. 아래 프롬프트를 그대로 입력하여 `/plan` 모드로 먼저 설계도를 검토합니다.
   ```text
   /plan
   LogPulse 프로젝트의 `src/logpulse/parser.py`와 `src/logpulse/analyzer.py`를 읽고,
   현재 코드에서 개선해야 할 점(타입 힌트, docstring, 예외 처리, 테스트 보강)을 정리해줘.
   계획이 승인되면 외부 라이브러리 추가 없이 리팩토링을 수행하고 단위 테스트를 통과시켜줘.
   ```
3. **확인 포인트**:
   - 에이전트가 코드를 바로 수정하지 않고, 먼저 수정 대상 파일 목록·구체적 변경안·검증 명령을 포함한 계획을 제시하는지 확인합니다.
   - 계획 승인 후 `update_steps` 진행 표시와 함께 테스트(`Ran 4 tests ... OK` 이상)가 통과하는지 확인합니다.

### Lab 1-2. `AGENTS.md`와 `.agents/rules/` 적용 검증

미리 준비된 기초 규칙과 스킬 템플릿을 프로젝트 루트로 복사해 활성화합니다.

```bash
cp level1_foundation/AGENTS.md .
cp -r level1_foundation/.agents .
```

적용된 `level1_foundation/AGENTS.md` 핵심 내용:
- 외부 의존성(`pyproject.toml` `dependencies = []`) 금지
- 모든 public 함수/클래스에 Google-style docstring 및 타입 힌트 필수
- Bearer 토큰 및 이메일 평문 노출 방지
- 변경 후 반드시 `PYTHONPATH=src python3 -m unittest discover -s tests -v` 실행

새 대화를 시작(`/new` 또는 New Conversation)한 뒤 아래 프롬프트를 입력합니다.
```text
@src/logpulse/analyzer.py 에 로그 내 민감정보(Bearer 토큰, 이메일)를 마스킹하는
`mask_sensitive_text(text: str) -> str` 함수를 추가하고 단위 테스트를 작성해줘.
```
- **확인 포인트**: 우리가 프롬프트에 "docstring을 써라", "표준 라이브러리만 써라", "unittest를 실행하라"고 적지 않았음에도 `AGENTS.md`와 `.agents/rules/python-style.md`에 의해 자동 준수되는 것을 확인합니다.

### Lab 1-3. `log-triage` 스킬을 이용한 Progressive Disclosure 장애 분석

이번에는 `.agents/skills/log-triage/SKILL.md`가 어떻게 필요할 때만 활성화되는지 확인합니다.

```text
@sample_logs/app_sample.log 파일에서 발생한 서비스 장애와 보안 이상 징후를 분석해줘.
```
- **확인 포인트**: 에이전트가 `SKILL.md`를 읽은 뒤 Runbook의 3단계 절차에 따라:
  1. `logpulse.cli --json`을 먼저 실행해 정량 지표(`error_rate_pct: 28.57%`, `p95_latency_ms: 3100.0`)를 수집하고,
  2. `order-api`/`payment-api` 09:02Z 구간 DB 풀 고갈 연쇄 장애 + `auth-api` 브루트포스 401/403 + SQLi 시도(`' OR 1=1 --`) + 평문 `Bearer sk-live-9988776655` 노출을 교차 진단하며,
  3. 심각도(CRITICAL/HIGH)별 구조화 보고서를 출력하는지 확인합니다.

### Lab 1-4. Hooks(`.agents/hooks.json`) 구조 점검

`level1_foundation/.agents/hooks.json`을 열어 구조를 확인합니다.
- `PreToolUse` (`matcher: "run_command"`): 파괴적 명령 패턴 감지 시 `exit 2`로 실행 전 차단
- `PostToolUse` (`matcher: "edit_file|write_file"`): 코드 편집 직후 `python3 -m compileall -q src/` 자동 실행으로 문법 오류 즉시 포착

---

## 3.5 기초 실습 체크리스트 & 트러블슈팅 FAQ

### 실습 완료 체크리스트
- [ ] `agy` 또는 IDE에서 `/plan` → 계획 승인 → 실행 → 검증 사이클을 1회 이상 완주했다.
- [ ] `AGENTS.md`와 `.agents/rules/python-style.md` 적용 전후 에이전트 출력의 일관성 차이를 확인했다.
- [ ] `SKILL.md`의 YAML `description`이 프롬프트와 매칭되어 Progressive Disclosure로 로드되는 과정을 확인했다.

### 트러블슈팅 FAQ
- **Q1. `AGENTS.md`를 추가했는데 에이전트가 규칙을 무시하는 것 같아요.**
  - 파일 위치가 현재 작업 디렉토리(CWD) 또는 그 상위 Git 루트 경로 안에 있는지 확인하세요. 또한 이미 진행 중인 긴 대화 도중 파일을 추가했다면, 새 대화(`/new`)를 시작해 상위 우선순위로 재탐색하게 하세요.
- **Q2. `run_command`가 샌드박스 권한 오류로 차단됩니다.**
  - `proceed-in-sandbox` 모드에서는 워크스페이스 외부 경로(`/etc`, 홈의 민감 파일)나 외부 네트워크 접근이 차단됩니다. 실습 프로젝트 내부 경로만 상대 경로로 지정해 실행하세요.
- **Q3. `SKILL.md`가 목록에는 보이는데 본문 절차를 안 따릅니다.**
  - YAML frontmatter의 `description`에 해당 도메인 키워드(예: `로그 분석`, `장애`, `triage`)가 명확히 적혀 있어야 모델이 활성화 시점을 판단할 수 있습니다.

---

# 4장. [초급] 서브에이전트 위임, 워크스페이스 격리, 모델 티어링

> **학습 목표**
> - 단일 에이전트를 여러 서브에이전트로 분리해야 하는 정확한 기준을 판단할 수 있다.
> - 서브에이전트 핵심 도구 4종(`define_subagent`, `invoke_subagent`, `send_message`, `manage_subagents`)과 Reactive Wakeup 비동기 모델을 설명할 수 있다.
> - `inherit` · `share` · `branch`(Git Worktree) 워크스페이스 격리 모드와 `flash_lite`~`pro` 모델 티어링으로 충돌과 비용을 제어할 수 있다.
> - **실습(LogPulse Lab 2)**: 보안·성능·테스트 3인 병렬 감사 및 `workspace="branch"` 격리 기능 구현을 수행한다.

---

## 4.1 언제 단일 에이전트를 쪼개야 하는가?

3장에서 배운 단일 에이전트 루프는 강력한 반면, 다음과 같은 징후가 보이면 즉시 **서브에이전트(Subagent)** 위임 패턴으로 전환해야 합니다.

1. **대용량 탐색으로 인한 메인 컨텍스트 오염**: 수십 개 파일의 `grep` 결과나 긴 테스트 로그를 메인 대화에 직접 쌓으면 이후 설계 추론 정확도가 급락합니다.
2. **서로 다른 전문 관점의 동시 감사**: 보안 취약점 점검, 성능 병목 분석, 테스트 커버리지 누락 점검처럼 관점이 독립적일 때 직렬 실행은 시간 낭비입니다.
3. **도구 권한의 분리(최소 권한 원칙)**: 감사(Auditor)는 절대 코드를 수정하면 안 되고(Read-Only), 구현 워커만 파일을 편집할 수 있어야 합니다.

---

## 4.2 서브에이전트 비동기 라이프사이클과 Reactive Wakeup

Antigravity의 서브에이전트는 동기 블로킹 함수가 아니라 **백그라운드 비동기 에이전트**로 동작합니다.

![서브에이전트 비동기 라이프사이클 & Reactive Wakeup 시퀀스](../assets/diagrams/diag_07_subagent_lifecycle.png)

### 핵심 도구 4종 해부

| 도구명 | 주요 파라미터 | 역할 및 사용 시점 |
| :--- | :--- | :--- |
| **`define_subagent`** | `Name`, `Description`, `SystemPrompt`, `EnableWriteTools`, `EnableMCPTools` | 재사용 가능한 커스텀 서브에이전트 타입 정의. 기본적으로 읽기·연구·메시징 도구는 자동 포함되며, 편집·명령 실행이 필요할 때만 `EnableWriteTools=True` 지정 |
| **`invoke_subagent`** | `TypeName` (`self`/`research`/커스텀), `Role`, `Prompt`, `Workspace`, `Model` | 백그라운드에서 서브에이전트 즉시 기동 후 고유 `conversationId` 반환. **여러 개를 한 턴에 동시 호출하면 즉시 병렬 실행됨** |
| **`send_message`** | `Recipient` (`conversationId`), `Message` | 이미 실행되었거나 완료된 서브에이전트에게 후속 질문/지시 전달 (**신규 생성보다 기존 컨텍스트 재활용 우선**) |
| **`manage_subagents`** | `Action` (`list` / `kill` / `kill_all`), `ConversationIds` | 실행 중인 직속 서브에이전트 상태 조회 및 종료 (종료 시 하위 자손과 `share`/`branch` 격리 워크스페이스도 함께 삭제됨) |

### 절대 수칙: 폴링(Polling) 금지 & Reactive Wakeup
서브에이전트를 실행한 뒤 메인 에이전트는 `sleep` 루프를 돌거나 상태를 반복 조회(Polling)할 필요가 없습니다. 서브에이전트가 완료되거나 차단되면 시스템이 **자동으로 부모 에이전트의 실행을 재개(Reactive Wakeup)**하고 결과 메시지를 컨텍스트에 직접 주입합니다.

---

## 4.3 워크스페이스 격리 전략과 모델 티어링

병렬로 여러 서브에이전트를 띄울 때 가장 먼저 부딪히는 실무 문제는 **"워커 A와 워커 B가 동시에 같은 파일을 고치다 서로의 코드를 덮어쓰는 충돌"**과 **"병렬 실행으로 인한 토큰 비용 폭증"**입니다.

![워크스페이스 격리 3모드와 모델 티어링 전략](../assets/diagrams/diag_08_workspace_isolation.png)

### 워크스페이스 격리 3모드 선택 기준

1. **`Workspace="inherit"` (기본값)**:
   - 부모와 **동일한 작업 디렉토리**를 직접 공유합니다.
   - 디스크 복제 비용이 없어 가장 빠르므로 **읽기 전용 탐색, 코드 감사, 단일 순차 작업**에 사용합니다.
   - 두 개 이상의 쓰기 워커에게 `inherit`를 동시에 주면 파일 충돌이 발생합니다.
2. **`Workspace="share"`**:
   - 부모의 Git 저장소 스토리지를 공유하는 **독립된 작업 사본**을 만듭니다.
   - 거대한 모노레포에서도 빠르게 격리된 빌드/테스트 환경을 띄울 때 적합합니다.
3. **`Workspace="branch"` (Git Worktree 완전 격리)**:
   - 부모로부터 **분기·복제된 독립 Git 브랜치/워크트리**를 생성합니다.
   - 다수의 개발 워커가 동시에 코드를 수정하고 `unittest`를 돌려도 서로 전혀 간섭하지 않습니다.
   - **주의**: `manage_subagents(Action="kill")`을 호출하면 `branch`와 `share` 워크스페이스가 삭제되므로, **반드시 변경된 패치나 커밋을 메인 워크스페이스에 통합(Integrate)한 뒤에 종료**해야 합니다.

### 모델 티어링 (Model Tiering) 비용·지연 최적화

`invoke_subagent`의 `Model` 파라미터로 서브에이전트마다 작업 난이도에 맞는 모델 티어를 배정할 수 있습니다.

| `Model` 티어 | 특성 | 적합한 서브에이전트 역할 |
| :--- | :--- | :--- |
| `flash_lite` | 초고속 · 최저 비용 | 단순 파일 분류, 테스트 누락 목록 추출, 대량 로그 필터링 |
| `flash` | 빠른 응답 · 균형 추론 | 보안/성능 정적 점검, 단위 테스트 작성, 국소 기능 구현 |
| `inherit` | 부모 모델 계승 (기본값) | 부모와 동일한 추론 깊이가 필요한 일관된 작업 |
| `pro` | 최고 추론력 · 높은 비용 | 복잡한 아키텍처 설계, 난해한 동시성/성능 버그 근본 분석 |

---

## 4.4 따라하기 실습: LogPulse Lab 2 (초급)

이 실습의 전체 프롬프트와 기대 결과 예시는 [examples/logpulse/level2_beginner/subagent_prompts.md](../examples/logpulse/level2_beginner/subagent_prompts.md)와 [expected_audit_report.md](../examples/logpulse/level2_beginner/expected_audit_report.md)에 수록되어 있습니다.

### Lab 2-1. 읽기 전용 3인 전문 서브에이전트 병렬 감사

`examples/logpulse` 워크스페이스에서 Antigravity(`agy` 또는 IDE/2.0)에 아래 프롬프트를 입력합니다.

```text
LogPulse 프로젝트(`src/logpulse/` 및 `sample_logs/app_sample.log`)에 대해 다음 3명의 읽기 전용 서브에이전트를
동시에 병렬 실행(invoke_subagent)해 감사해줘.
각 서브에이전트는 서로의 컨텍스트를 오염시키지 말고, 완료 후 핵심 발견 사항만 요약해 보고하도록 해줘.

1. Security Auditor (Model: flash):
   - 민감정보 노출(Bearer 토큰, 이메일 평문 출력), 로그 인젝션, 입력 검증 취약점 점검
2. Performance Analyst (Model: flash):
   - `parse_file` 대용량 파일 메모리 사용(전체 리스트 적재 vs 제너레이터), `_percentile` 계산, O(N) 최적화 포인트 점검
3. Test Coverage Reviewer (Model: flash_lite):
   - `tests/test_logpulse.py`에서 누락된 엣지 케이스(빈 파일, 잘못된 `--slow-ms`, 인용부호 미종료 로그, 0ms 지연 등) 목록 추출

세 에이전트가 모두 완료되면 결과를 종합해 표 형태로 보고해줘.
```

**관찰 포인트:**
1. Antigravity가 `invoke_subagent`를 **한 턴에 3회 연속(병렬)** 호출하며 각각 `Role`과 `Model`(`flash`, `flash`, `flash_lite`)을 다르게 지정하는지 확인합니다.
2. 각 서브에이전트가 읽은 수백 줄의 코드와 탐색 흔적은 메인 컨텍스트에 남지 않고, 최종 요약만 메인 오케스트레이터로 돌아옵니다.
3. Antigravity 2.0 App 사용 시 좌측/보조 패널(Auxiliary Pane)의 **Subagents** 탭에서 3명의 진행 상태와 각자의 `conversationId` 로그를 실시간으로 열어볼 수 있습니다.

### Lab 2-2. `define_subagent` + `workspace="branch"` 병렬 구현 및 통합

이제 감사 결과를 바탕으로 두 명의 쓰기 가능(Write-enabled) 서브에이전트가 서로 다른 모듈을 동시에 수정하도록 구성합니다.

```text
다음 순서대로 서브에이전트를 정의하고 격리된 브랜치 워크스페이스에서 병렬 실행해줘.

1. `define_subagent`로 `EnableWriteTools=True`인 `logpulse-developer` 타입을 정의해줘.
2. 아래 두 작업을 `workspace="branch"`로 동시에 `invoke_subagent` 해줘:
   - Worker A (Role: "Security Masking Dev"): `analyzer.py`의 `critical_messages` 생성 시
     Bearer 토큰(`sk-...`)과 이메일을 마스킹(`***`)하는 기능과 테스트 추가
   - Worker B (Role: "Streaming Parser Dev"): `parser.py`에 대용량 파일을 줄 단위로 스트리밍하는
     `iter_parse_file()` 제너레이터 함수와 테스트 추가
3. 두 서브에이전트가 완료되면 각각의 변경 diff/패치를 확인해 현재 워크스페이스에 안전하게 통합하고,
   `PYTHONPATH=src python3 -m unittest discover -s tests -v` 실행 후 `manage_subagents(Action="kill_all")`로 정리해줘.
```

**핵심 체크 포인트:**
- Worker A(`analyzer.py`)와 Worker B(`parser.py` + `tests/test_logpulse.py`)가 각자의 `branch` 워크스페이스에서 동시에 파일을 편집하고 각자 테스트를 돌려도 파일 충돌이 일어나지 않습니다.
- 부모 에이전트가 두 브랜치의 변경 사항을 메인 워크스페이스에 반영하고 전체 테스트를 통합 검증한 **뒤에** `kill_all`이 호출되는지 확인합니다.

### Lab 2-3. `send_message`로 기존 서브에이전트 재활용하기

서브에이전트가 아직 살아 있다면(`kill` 전), 새 서브에이전트를 띄우는 대신 `send_message`로 기존 대화 문맥을 이어갈 수 있습니다.

```text
방금 만든 Security Masking Dev 서브에이전트의 conversationId로 `send_message`를 보내서,
"Bearer 토큰 외에 `password=` 또는 `api_key=` 패턴도 마스킹 규칙에 포함했을 때
정규식 성능 영향이 없는지 추가 검토해줘"라고 요청해줘.
```

---

## 4.5 초급 실습 체크리스트 & 트러블슈팅 FAQ

### 실습 완료 체크리스트
- [ ] `invoke_subagent` 3개를 한 턴에 병렬 호출해 `research` / `self` 컨텍스트 격리를 확인했다.
- [ ] `define_subagent(EnableWriteTools=True)`로 쓰기 가능한 커스텀 개발자 에이전트를 정의했다.
- [ ] `workspace="branch"` 격리 실행 후 결과를 메인에 통합한 다음 `manage_subagents`로 정리했다.
- [ ] `flash_lite`, `flash`, `pro` 모델 티어링 기준을 실제 프롬프트에 적용해 보았다.

### 트러블슈팅 FAQ
- **Q1. `workspace="branch"`에서 서브에이전트가 코드를 다 고쳤는데, 메인 폴더에 반영이 안 돼 있어요.**
  - `branch`는 격리된 클론/워크트리에서 작업하므로, 부모 에이전트에게 **"서브에이전트의 패치/파일 변경을 현재 워크스페이스에 통합(integrate)한 뒤 kill 하라"**고 명시해야 합니다. 통합 전에 `kill`을 실행하면 변경 사항이 함께 삭제됩니다!
- **Q2. 단순한 파일 1개 수정인데도 서브에이전트를 여러 개 띄우는 게 좋을까요?**
  - 아닙니다. 서브에이전트 생성에는 초기 컨텍스트 부트스트랩 비용이 듭니다. 파일 1~2개 수정은 단일 에이전트(Level 1)가 훨씬 빠르고 저렴하며, **3개 이상의 독립 탐색·병렬 구현·대량 노이즈 격리**가 필요할 때만 서브에이전트를 사용하세요.
- **Q3. 서브에이전트가 완료될 때까지 `sleep`으로 기다리게 해야 하나요?**
  - 절대 안 됩니다. Antigravity는 Reactive Wakeup으로 자동 재개되므로 폴링이나 `sleep`을 쓰지 않습니다.

---

# 5장. [중급] 코드 기반 동적 오케스트레이션 `run_workflow` & 스케줄링

> **학습 목표**
> - 프롬프트 기반 위임과 코드 기반 오케스트레이션(`run_workflow`)의 결정적 차이를 설명할 수 있다.
> - `phase()`, `agent()`, `parallel()`, `pipeline()`, `log()`, `call_tool()`, `trajectory()` 프리미티브와 JSON `schema` 계약을 활용해 재현 가능한 Python 워크플로우를 작성할 수 있다.
> - 컨텍스트 유지 멀티턴 에이전트(`a = agent(...)` → `await a(...)`)로 Evaluator-Optimizer 루프를 구현할 수 있다.
> - `schedule` 도구(Cron / Timer / Daemon / `TimerCondition`)로 백그라운드 자동화를 설계할 수 있다.
> - **실습(LogPulse Lab 3)**: 다중 파일 Fan-out 코드 리뷰 워크플로우와 Stateful 수정-재검증 파이프라인을 실행한다.

---

## 5.1 왜 프롬프트 위임만으로는 부족한가?

4장의 `invoke_subagent`는 자연어 지시로 2~5개 정도의 서브에이전트를 유연하게 띄우기에 훌륭하지만, 실무 자동화 공정에서는 다음과 같은 한계가 드러납니다.

- **반복 횟수의 비결정성**: "이 폴더의 모든 `.py` 파일 30개를 빠짐없이 리뷰하라"고 자연어로 지시하면 LLM이 일부 파일을 건너뛰거나 중간에 합쳐서 처리할 위험이 있습니다.
- **출력 스키마 보장 부재**: 후속 파이프라인(CI 게이트, Slack 알림)이 JSON 필드를 파싱해야 하는데 자연어 응답 형식이 매번 흔들립니다.
- **복잡한 제어 흐름**: "먼저 파일 목록을 뽑고 → 전체 병렬 리뷰 후 → 위험도 `HIGH`인 것만 순차 파이프라인으로 수정안을 만든 뒤 → 원 리뷰어가 재검증한다"는 로직은 **자연어가 아니라 Python 코드**로 제어할 때 100% 정확합니다.

이 지점이 바로 Level 3 — **`run_workflow` (코드 기반 동적 오케스트레이션)**의 영역입니다.

---

## 5.2 `run_workflow` 핵심 프리미티브 완전 해부

`run_workflow`는 Python 3.8+ 프로세스에서 **Top-level `await`**를 지원하는 오케스트레이션 스크립트를 실행합니다.

![run_workflow 코드 기반 Fan-out / Pipeline & Schema 계약](../assets/diagrams/diag_09_workflow_fanout_pipeline.png)

### 핵심 내장 프리미티브 요약

| 프리미티브 | 시그니처 및 동작 | 실무 핵심 포인트 |
| :--- | :--- | :--- |
| **`phase(name)`** | UI/로그 그룹 구분선 시작 | `"Discover"`, `"Review"`, `"Synthesize"`처럼 단계를 나누어 관측성 향상 |
| **`agent(prompt, schema, role, type_name, workspace, model)`** | 에이전트 정의 (지연 실행). `await agent(...)`로 1회 실행 | **`schema`(JSON Schema) 필수**: 에이전트가 `finish` 도구로 스키마에 맞는 결과를 반환하지 않으면 워크플로우 실패 처리 |
| **`parallel(items, fn)`** | `items`의 각 원소에 `fn(item)`을 동시 실행하고 입력 순서대로 결과 리스트 반환 | **Fail-Fast**: 병렬 실행 중 1개 에이전트가 실패하면 나머지 형제 에이전트도 즉시 취소됨 |
| **`pipeline(items, fn)`** | `items`를 한 번에 하나씩 순차 실행하고 결과 리스트 반환 | 공유 리소스 수정, 누적 상태, API 레이트 리밋 보호가 필요한 직렬 공정에 사용 |
| **`log(*args)`** | 워크플로우 UI 카드와 `Logs:` 섹션에 진행 로그 출력 | 디버깅과 진행 현황 요약 기록 |
| **`call_tool(name, **args)`** | 스크립트에서 직접 도구(`read_file`, `run_command` 등) 호출 | LLM 추론 없이 결정론적 파일/명령 실행 시 토큰 0 소모 (`ToolError` 예외 처리 가능) |
| **`trajectory(...)`** | `run_workflow` 호출 **이전** 부모 대화의 스텝 이력 조회 | 과거 실패한 `run_command` 출력만 추출해 디버깅 컨텍스트로 전달 |

### 반드시 기억해야 할 런타임 특성 3가지
1. **컨텍스트 고립**: 워크플로우 내부의 각 `agent()`는 **워크플로우 파이썬 스크립트도, 서로 다른 형제 에이전트도 볼 수 없습니다**. 필요한 모든 파일 경로나 선행 데이터는 반드시 `prompt` f-string에 명시적으로 주입해야 합니다.
2. **Ephemeral Worktree 수명**: `workspace="branch"` 또는 `"share"`로 생성된 작업 공간은 `await agent(...)` 종료 시 또는 워크플로우 종료 시 **자동 삭제**됩니다. 따라서 수정 결과가 사라지지 않도록 커밋/업로드하거나 패치/코드 스니펫을 `finish` 스키마로 반환하게 설계해야 합니다.
3. **JSON Schema 계약 강제**: 자유 텍스트 응답이 필요할 때도 `schema={"type": "string"}`을 명시해야 하며, 실무에서는 `enum`, `required`, `properties`를 활용해 기계가 즉시 검증 가능한 계약을 정의합니다.

---

## 5.3 컨텍스트 유지 멀티턴 에이전트 · `trajectory()` · `schedule()`

![컨텍스트 유지 멀티턴 에이전트 · trajectory() · schedule() 아키텍처](../assets/diagrams/diag_10_stateful_agent_trajectory.png)

### 패턴 A: Stateful Multi-Turn Agent (Evaluator-Optimizer 루프)
일회성 실행은 `await agent(prompt, schema)`를 쓰지만, 같은 에이전트가 여러 턴에 걸쳐 기억을 유지하며 피드백해야 할 때는 **인스턴스를 변수에 담아 호출**합니다.

```python
reviewer = agent("You review Python code strictly.", role="Senior Reviewer", model="pro")
bugs = await reviewer("List up to 3 bugs in parser.py.", {"type": "array", "items": {"type": "string"}})
fixes = await parallel(bugs, lambda b: agent(f"Propose a fix for: {b}", {"type": "string"}, model="flash"))
verdict = await reviewer(f"Proposed fixes: {fixes}. Are all bugs resolved?", {"type": "boolean"})
del reviewer  # 명시적 정리 (생략 시 워크플로우 종료 시 자동 정리)
```
> **주의**: 하나의 에이전트 객체는 `await agent(...)`로 일회성 대기하거나 `a(...)`로 다중 턴 호출하는 것 중 **한 가지 방식만** 사용해야 합니다.

### 패턴 B: `trajectory()`로 과거 에러만 정밀 마이닝
부모 대화에서 테스트를 돌리다 에러가 났다면, 워크플로우에서 테스트를 다시 실행할 필요 없이 `trajectory(tools=["run_command"], last=10)`으로 직전 실패 스텝의 `s.output`만 잘라내어 에이전트에 넘길 수 있습니다. (이미 메모리에서 `CLEARED`된 오래된 출력은 대화 디렉토리의 `transcript_full.jsonl`에서 조회합니다.)

### 패턴 C: `schedule` 도구를 이용한 Cron / Timer / Daemon 자동화
- **반복 크론 (`CronExpression`)**: 예) `"0 9 * * 1-5"` (평일 오전 9시마다 로그 헬스체크). 현재 세션이 끝난 뒤에도 계속 돌아야 하는 상시 감시 작업은 `IsDaemon=True`를 설정합니다. 정각 지터(Jitter) 없이 정확한 시각이 필요할 때만 `ExactTiming=True`를 씁니다.
- **조기 취소 타이머 (`DurationSeconds` + `TimerCondition`)**: 절대 셸에서 `sleep` 명령을 쓰지 말고 `schedule` 타이머를 사용합니다. `TimerCondition="any"` 또는 특정 서브에이전트 ID를 지정하면, 타임아웃 전에 응답이 도착하는 즉시 타이머가 자동 취소되며 깨어납니다.

---

## 5.4 따라하기 실습: LogPulse Lab 3 (중급)

`examples/logpulse/level3_intermediate/`에 실제 실행 가능한 워크플로우 스크립트 2종이 준비되어 있습니다.

### Lab 3-1. 다중 파일 Fan-out 코드 리뷰 (`workflow_code_review.py`)

먼저 스크립트 핵심 구조를 확인합니다([examples/logpulse/level3_intermediate/workflow_code_review.py](../examples/logpulse/level3_intermediate/workflow_code_review.py)).
1. `phase("Discover")`: `src/logpulse` 아래 `__init__.py`를 제외한 `.py` 파일 목록을 `array` 스키마로 수집 (`flash_lite` 티어).
2. `phase("Parallel Code Review")`: `parallel(files, ...)`로 각 파일마다 격리된 리뷰 에이전트를 병렬 실행 (`flash` 티어), 결과를 `{"file", "risk_level": ["LOW","MEDIUM","HIGH"], "issues", "summary"}` JSON Schema로 강제 반환.
3. `phase("Aggregate Report")`: `HIGH` 위험 파일 수를 집계해 `log()`와 `print(json.dumps(...))`로 반환.

**따라하기 실행 프롬프트:**
```text
`run-workflow` 스킬 규격에 따라 `examples/logpulse/level3_intermediate/workflow_code_review.py`를
`run_workflow` 도구로 실행해줘.
Cwd는 `<repo-root>/examples/logpulse`로 지정하고,
Args는 `{"target_dir": "src/logpulse"}`로 전달해줘.
완료되면 각 파일의 위험도와 발견 이슈를 요약 표로 보여줘.
```

### Lab 3-2. Stateful 리뷰어 + Pipeline 검증 루프 (`workflow_fix_verify.py`)

`workflow_fix_verify.py`는 다음 4단계 파이프라인을 수행합니다.
1. `trajectory(tools=["run_command"], last=10)`으로 최근 실패한 명령 이력이 있다면 최대 1,500자 슬라이스로 추출합니다.
2. `reviewer = agent(..., model="pro")`를 생성해 Turn 1에서 개선 과제 최대 3건을 도출합니다.
3. `pipeline(defects, ...)`로 각 과제에 대한 구체적 코드 수정안과 테스트 아이디어를 순차 설계합니다.
4. **동일한 `reviewer` 인스턴스**에게 Turn 2 검증을 요청해, Turn 1의 기준과 일관되게 `{"approved": boolean, "feedback": string}` 판정을 받습니다.

**따라하기 실행 프롬프트:**
```text
`examples/logpulse/level3_intermediate/workflow_fix_verify.py`를 `run_workflow`로 실행해줘.
(Cwd: `<repo-root>/examples/logpulse`)
실행 완료 후 `Logs:`와 `Output:`을 분석해, reviewer가 Turn 1과 Turn 2에서 일관된 기준을 유지했는지 설명해줘.
```

### Lab 3-3. `schedule` 백그라운드 모니터링 실습

```text
매일 평일 오전 9시(`0 9 * * 1-5`)에 `examples/logpulse/sample_logs/app_sample.log`에 대해
LogPulse CLI를 실행하고 에러율 10% 초과 시 요약 보고하도록 `schedule`을 등록하는 예시를 실행해본 뒤,
`manage_task`로 활성 스케줄 목록을 확인하고 실습용 스케줄은 즉시 `kill`로 정리해줘.
```

---

## 5.5 중급 실습 체크리스트 & 트러블슈팅 FAQ

### 실습 완료 체크리스트
- [ ] `workflow_code_review.py`를 `run_workflow`로 실행해 `Discover → Parallel Review → Aggregate` 로그와 JSON 출력을 확인했다.
- [ ] `workflow_fix_verify.py`에서 `reviewer = agent(...)` 다중 턴 컨텍스트 유지와 `del reviewer` 정리를 확인했다.
- [ ] `schedule` 등록 및 `manage_task(Action="list"|"kill")` 제어를 경험했다.

### 트러블슈팅 FAQ
- **Q1. `python3 workflow_code_review.py`를 터미널에서 직접 실행했더니 `SyntaxError: 'await' outside function`이 발생해요.**
  - 정상입니다. `workflow_*.py` 파일은 일반 Python 스크립트가 아니라 Antigravity의 **`run_workflow` 도구 전용 스크립트**입니다. `run_workflow` 런타임이 Top-level `await`와 `phase`, `agent`, `parallel` 프리미티브를 자동 주입하여 실행합니다.
- **Q2. 워크플로우 실행 중 "Agent ended without calling finish" 오류가 났어요.**
  - 하위 에이전트 프롬프트가 모호하거나 도구 실행 중 턴을 종료해 버린 경우입니다. 프롬프트 끝에 `"반드시 지정된 JSON schema 형식으로 finish 도구를 호출해 결과를 반환하라"`는 지침을 명시하세요.
- **Q3. `parallel()`에서 파일 10개 중 1개가 실패하니 나머지 9개 결과도 못 받고 전체가 실패했어요.**
  - `parallel()`은 기본적으로 Fail-Fast로 동작합니다. 부분 실패를 허용해야 하는 대량 배치라면, `fn`을 `async def safe_worker(item): try: return await agent(...) except Exception as e: return {"error": str(e)}` 형태로 감싸 예외를 결과 객체로 변환하세요.

---

# 6장. [고급] `/swarm` 멀티 워커 협업, Python SDK 통합, 프로덕션 거버넌스

> **학습 목표**
> - `/swarm`의 Shared Append-Only Message Board와 Coordinator · Workers · Adversarial Verifiers 3각 협업 구조를 설계할 수 있다.
> - `swarm` 도구 액션(`add`, `status`, `model`, `kill`), 샤딩(`n`/`tasks`), 대화 분기(`fork`) 및 Swarm Board(`/swarm board`, `Alt+S`)를 능숙하게 제어할 수 있다.
> - `google-antigravity` Python SDK로 외부 애플리케이션·CI/CD에 에이전트 스트리밍(`thoughts`, `tool_calls`)을 통합할 수 있다.
> - 엔터프라이즈 프로덕션 도입을 위한 권한·샌드박스·비용·감사 4대 거버넌스 체계를 수립할 수 있다.
> - **실습(LogPulse Lab 4)**: `/swarm`으로 LogPulse v0.2 병렬 업그레이드를 수행하고 `sdk_orchestrator.py` 파이프라인을 검증한다.

---

## 6.1 `/swarm` 멀티 워커 협업 아키텍처

5장의 `run_workflow`가 **"코드가 흐름을 고정 제어하는 정형 파이프라인"**이라면, Level 4의 **`/swarm`**은 **"복수의 자율 에이전트가 공유 메시지 보드를 통해 동적으로 토론·구현·검증·병합하는 협업 팀"**입니다.

![Swarm Command Center 개념도](../assets/images/swarm_command_center_visual.png)

![/swarm 멀티 워커 협업 & Shared Message Board 아키텍처](../assets/diagrams/diag_11_swarm_board_architecture.png)

### 핵심 아키텍처 요소 4가지

1. **Shared Append-Only Message Board (공유 메시지 보드)**
   - 스웜의 모든 멤버가 읽고 쓸 수 있는 투명한 공개 게시판입니다.
   - 워커는 새 대화로 시작해 부모 대화를 보지 못하므로, Coordinator가 `swarm(action="add", brief=...)`로 게시하는 **공개 브리프(Brief)**에 작업 범위·완료 기준(Definition of Done)을 명확히 담아야 합니다.
   - **Zero-Token Idle 대기**: 작업을 마치고 대기 중인 워커(`waiting` 상태)는 토큰을 전혀 소모하지 않고 잠들어 있다가, 보드에 자신의 `@이름`을 멘션하는 새 메시지가 올라오면 즉시 깨어납니다.
2. **3각 역할 분담 (Coordinator · Specialized Workers · Adversarial Verifiers)**
   - **Coordinator**: 고추론 모델로 전체 목표를 분해하고 워커를 소환(`add`), 브랜치 병합 및 최종 종합을 담당합니다.
   - **Specialized Workers**: `workspace="branch"` 또는 `"share"` 격리 환경에서 동시에 서로 다른 모듈(예: JSONL 파서 vs 이상 탐지 룰)을 구현합니다.
   - **Adversarial Verifier (적대적 검증자)**: 구현 워커와 분리된 관점에서 엣지 케이스·보안 결함·회귀 테스트를 공격적으로 검증해 결함을 반려합니다.
3. **고급 생성 및 제어 옵션 (`swarm` 도구)**
   - **샤딩(`n` / `tasks`)**: 동일한 브리프 템플릿으로 다수의 동종 워커(`<name>-1`..`<name>-k`)를 한 번에 생성할 때 사용합니다.
   - **대화 분기(`fork`)**: 새 워커가 빈 상태에서 시작하는 대신 기존 멤버나 `"coordinator"`의 대화 히스토리를 복제해 이어받습니다.
   - **모델 핫스왑(`model`)**: 특정 워커가 쿼터/용량 한계에 걸리거나 더 가벼운 모델로 전환해야 할 때, `kill` 후 새로 생성하지 않고 `waiting` 상태 워커의 모델만 교체해 대화를 이어갑니다.
4. **Swarm UI / CLI 관측성 (`/swarm board` / `Alt + S`)**
   - **Live Feed**: 에이전트 팀 간의 실시간 메시지와 의사결정 로그
   - **Members Roster**: 각 워커의 상태(`working`, `waiting`, `stopped`, `killed`), 모델 티어, 도구 활동량 모니터링 및 수동 개입
   - **Interactive Graph Replay**: 초기 프롬프트에서 최종 코드 Diff로 수렴하는 전 과정을 타임라인으로 되감아 재생

> **절대 수칙 — Land First, Kill Later**: `swarm(action="kill")`은 워커를 영구 종료시키고 해당 워커의 `share` / `branch` 격리 디렉토리를 삭제합니다. 반드시 워커의 변경 사항을 메인 작업본에 병합(Land)하고 통합 테스트를 통과한 뒤 `kill`을 실행하세요.
> *(참고: `swarm` 도구는 사용자가 `/swarm`을 명시적으로 호출했거나 이미 활성화된 스웜 세션에서만 사용합니다.)*

---

## 6.2 Antigravity Python SDK 프로덕션 파이프라인

터미널이나 IDE UI 바깥의 백엔드 서비스, 웹훅 서버, CI/CD 파이프라인 내부에서 Antigravity 에이전트를 프로그래밍 방식으로 제어하려면 공식 **Antigravity Python SDK**를 사용합니다.

![Python SDK 프로덕션 파이프라인 & 엔터프라이즈 거버넌스](../assets/diagrams/diag_12_sdk_production_pipeline.png)

### 설치 및 핵심 API 구조

```bash
# 플랫폼별 컴파일된 런타임 바이너리가 포함된 PyPI 휠 설치
pip install google-antigravity
```

- **`LocalAgentConfig` & `CapabilitiesConfig`**:
  - 에이전트는 기본적으로 **안전한 읽기 전용(Read-Only) 모드**로 실행됩니다.
  - 파일 편집(`edit_file`)이나 명령 실행(`run_command`) 권한을 주어야 할 때만 명시적으로 `capabilities=CapabilitiesConfig()`를 전달합니다.
- **`async with Agent(config) as agent:`**:
  - 비동기 컨텍스트 매니저가 런타임 바이너리 탐색, 도구 바인딩, 훅 등록, 종료 정리를 자동 관리합니다.
- **실시간 3채널 스트리밍**:
  - `async for token in response`: 최종 응답 토큰 실시간 스트리밍
  - `async for thought in response.thoughts`: 에이전트 내부 추론 과정 실시간 모니터링
  - `async for call in response.tool_calls`: 에이전트가 호출하는 도구명(`call.name`)과 인자(`call.args`)를 실시간으로 감시하여 보안 감사 로그에 기록

---

## 6.3 프로덕션 엔터프라이즈 거버넌스 4대 통제 체계

팀이나 사내 프로덕션 파이프라인에 오케스트레이션을 도입할 때는 아래 4가지 통제 기준을 반드시 수립해야 합니다.

1. **권한 계층 분리 (Global vs Project Policy)**
   - 전역 설정은 보수적(`proceed-in-sandbox` 또는 `request-review`, 외부 파일 접근 `ask`)으로 잠그고, 프로젝트별 설정에서 필요한 범위만 최소한으로 허용합니다.
2. **샌드박스 보안 경계 (Sandbox-First)**
   - `BypassSandbox=False`를 기본 원칙으로 유지하고, 외부 네트워크/브라우저 도메인 Allowlist와 Command Denylist를 명시해 프롬프트 인젝션으로 인한 데이터 유출을 원천 차단합니다.
3. **비용·쿼터 가드레일 (Cost Guardrails)**
   - 무분별한 `pro` 모델 Fan-out을 금지하고, 탐색/리뷰는 `flash`·`flash_lite`, 설계/적대적 검증에만 `pro`를 배정합니다. Python 코드로 전처리 가능한 정량 계산(예: 로그 파싱·통계)은 SDK 호출 전에 일반 Python 코드로 먼저 압축한 뒤 요약 페이로드만 LLM에 전달합니다.
4. **감사 추적성 및 HITL (Auditability & Human-in-the-Loop)**
   - 대화 트랜스크립트(`transcript.jsonl`, `transcript_full.jsonl`)와 SDK `response.tool_calls`를 중앙 로그에 보존하고, 프로덕션 배포·DB 스키마 변경 전에는 인간 승인 단계를 둡니다.

---

## 6.4 따라하기 실습: LogPulse Lab 4 (고급)

### Lab 4-1. `/swarm`으로 LogPulse v0.2 병렬 업그레이드

`examples/logpulse` 워크스페이스에서 `/swarm`을 입력해 Coordinator + 2 Workers + 1 Adversarial Verifier 편대를 가동합니다. 전체 가이드는 [examples/logpulse/level4_advanced/swarm_brief_guide.md](../examples/logpulse/level4_advanced/swarm_brief_guide.md)를 참조하세요.

```text
/swarm
LogPulse 프로젝트(`examples/logpulse`)를 v0.2로 업그레이드하자.
너는 Coordinator로서 전체 작업을 조율하고, 아래 3명의 워커를 구성해 병렬로 진행한 뒤 최종 병합 및 테스트까지 완료해줘.

1. `worker-jsonl` (workspace="branch"):
   - `src/logpulse/parser.py`를 확장해 일반 key=value 로그뿐만 아니라
     JSONL(`{"timestamp":..., "level":..., "service":...}`) 포맷도 자동 감지해 파싱하도록 구현.
   - 관련 단위 테스트를 `tests/test_logpulse.py`에 추가.

2. `worker-rules` (workspace="branch"):
   - `src/logpulse/analyzer.py`에 보안/장애 이상 탐지 룰 엔진 추가:
     (a) 동일 경로 연속 401/403 3회 이상 시 `BRUTE_FORCE_SUSPECTED` 경보
     (b) `Bearer ` 또는 이메일 민감정보 마스킹 함수 `mask_sensitive_text()` 적용
   - 관련 단위 테스트 추가.

3. `verifier` (workspace="inherit", model="pro"):
   - 두 워커가 작업을 마치고 보고하면, 적대적 검증자(Adversarial Verifier)로서
     엣지 케이스(깨진 JSON 라인, 빈 파일, 마스킹 누락, 기존 테스트 회귀)를 공격적으로 테스트하고 diff를 감사.

모든 작업은 Coordinator가 메인 작업본에 병합(Land)하고
`PYTHONPATH=src python3 -m unittest discover -s tests -v` 통과를 확인한 뒤에만 워커를 kill 해줘.
```

**관전 및 제어 포인트:**
- Antigravity 2.0 App 또는 CLI에서 `/swarm board`(`Alt + S`)를 열어 메시지 보드의 브리프 게시, 워커의 `working` ↔ `waiting` 상태 전환, Verifier의 검증 리포트를 실시간으로 관찰합니다.
- 모든 테스트가 통과해 Coordinator가 작업을 마칠 때, 각 워커가 `kill`되기 전에 변경 사항이 메인 폴더에 정상 병합되었는지 `git status` / `unittest`로 확인합니다.

### Lab 4-2. Python SDK 오케스트레이터 실행 (`sdk_orchestrator.py`)

[examples/logpulse/level4_advanced/sdk_orchestrator.py](../examples/logpulse/level4_advanced/sdk_orchestrator.py)는 **1) 일반 Python 코드로 LogPulse 정량 지표를 먼저 압축(`build_triage_prompt`)해 토큰을 절약한 뒤**, **2) `google-antigravity` SDK의 `Agent`, `LocalAgentConfig`(기본 Read-Only), `response.thoughts`, `response.tool_calls`를 비동기 스트리밍하는** 프로덕션 표준 패턴을 구현합니다.

`google-antigravity` SDK가 설치되지 않은 환경에서도 `--dry-run` 플래그로 전체 스트리밍 파이프라인을 즉시 시뮬레이션할 수 있습니다.

```bash
cd examples/logpulse

# 1) 시뮬레이션 모드 실행 (SDK 미설치 환경에서도 동작)
python3 level4_advanced/sdk_orchestrator.py --dry-run sample_logs/app_sample.log

# 2) 실제 SDK 환경에서 실행 (pip install google-antigravity 설치 후)
python3 level4_advanced/sdk_orchestrator.py sample_logs/app_sample.log
```

**`--dry-run` 실행 결과 확인:**
```text
[DRY-RUN] Initializing LocalAgentConfig (read-only safety mode)...
[Thinking] Analyzing LogPulse metrics: error_rate > 20%, p95 latency spike detected.
[Thinking] Correlating order-api and payment-api 500/502/504 errors around 09:02Z.
[Thinking] Checking for auth-api 401/403 brute-force sequence and malformed log lines.
[Executing Tool] read_file with args: {'Path': 'sample_logs/app_sample.log', 'StartLine': 1, 'EndLine': 30}

--- [Agent Final Report] ---
1. 긴급 장애 서비스: `order-api` 및 `payment-api` (09:02Z 구간 DB 커넥션 풀 고갈 및 게이트웨이 타임아웃)
2. 보안 경보: `auth-api` `/v1/login` 연속 401/403 발생 및 평문 Bearer 토큰 로그 노출 확인
...
```

### Lab 4-3. 팀 도입 거버넌스 체크리스트 점검

실습 마무리로 [examples/logpulse/level4_advanced/governance_checklist.md](../examples/logpulse/level4_advanced/governance_checklist.md)의 12개 항목을 팀의 실제 프로젝트에 대입해 점검합니다.

---

## 6.5 고급 실습 체크리스트 & 종합 트러블슈팅

### 실습 완료 체크리스트
- [ ] `/swarm` 브리프 작성 시 각 워커의 소유 범위(Ownership)와 완료 기준(DoD)을 명확히 분리했다.
- [ ] `Land First, Kill Later` 원칙에 따라 `branch` 워커 종료 전 메인 병합 및 테스트 통과를 확인했다.
- [ ] `sdk_orchestrator.py`에서 전처리 압축 + `LocalAgentConfig` Read-Only 기본값 + `thoughts`/`tool_calls` 병행 스트리밍 패턴을 이해했다.

### 종합 트러블슈팅 가이드
- **Q1. `/swarm`에서 워커가 내 작업 중이던 다른 대화 내용을 모르고 엉뚱한 가정을 해요.**
  - 스웜 워커는 기본적으로 **깨끗한 새 컨텍스트**로 시작하며 부모 대화를 읽지 못합니다. 모든 맥락을 `brief`에 명시하거나, 꼭 필요하다면 `fork="coordinator"` 옵션을 사용해 대화를 분기하세요.
- **Q2. 스웜 실행 도중 특정 워커가 쿼터 제한에 걸려 멈췄어요.**
  - 해당 워커를 `kill`하지 마세요(`kill`하면 대화가 영구 소멸됩니다). `swarm(action="model", name="<워커명>", model="flash")`로 다른 모델로 전환하면 기존 컨텍스트를 유지한 채 중단된 작업부터 재개합니다.
- **Q3. Python SDK를 `pip`로 설치했는데 실행 시 바이너리 오류가 발생해요.**
  - `google-antigravity` SDK는 플랫폼별 컴파일된 런타임 바이너리가 포함된 PyPI wheel에 의존합니다. 소스 복사나 비표준 미러 대신 `pip install google-antigravity`로 공식 wheel을 설치해야 합니다.

---

## 6.6 과정 총정리 및 다음 학습 로드맵

| 단계 | 핵심 무기 | 언제 쓰는가? |
| :--- | :--- | :--- |
| **Level 1 (기초)** | Plan-Execute, `AGENTS.md`, `SKILL.md`, `hooks.json` | 단일 모듈 개발, 팀 코딩 규칙 강제, 반복 장애 대응 Runbook |
| **Level 2 (초급)** | `invoke_subagent`, `workspace="branch"`, 티어링 | 독립 관점 병렬 감사, 2~5개 모듈 동시 구현, 컨텍스트 오염 차단 |
| **Level 3 (중급)** | `run_workflow` (`parallel`/`pipeline`/Schema), `schedule` | 대량 파일 결정론적 순회 리뷰, Evaluator-Optimizer 루프, 주기적 감시 |
| **Level 4 (고급)** | `/swarm` (Shared Board + Verifier), Python SDK | 대규모 장시간 병렬 엔지니어링, 사내 CI/CD·웹훅 서비스 통합 |

축하합니다! 이제 단일 프롬프트를 넘어 **설계·격리·코드 오케스트레이션·자율 스웜·프로덕션 거버넌스**까지 Antigravity Orchestration의 전 스펙트럼을 실무에 적용할 준비가 되었습니다.

---
