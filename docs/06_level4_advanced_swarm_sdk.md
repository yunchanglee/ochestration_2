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
