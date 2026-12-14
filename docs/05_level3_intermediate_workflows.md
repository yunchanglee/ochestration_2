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
