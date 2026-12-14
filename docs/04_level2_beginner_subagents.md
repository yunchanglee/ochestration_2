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
