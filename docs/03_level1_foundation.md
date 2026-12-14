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
