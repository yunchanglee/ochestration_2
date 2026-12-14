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
