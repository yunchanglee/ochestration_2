# Level 4 (고급) 프로덕션 오케스트레이션 거버넌스 체크리스트

엔터프라이즈 환경에 Antigravity 오케스트레이션(`agy`, `run_workflow`, `/swarm`, Python SDK)을 도입하기 전 반드시 점검해야 할 12개 통제 항목입니다.

## 1. 권한 및 실행 경계 (Permissions & Sandbox)
- [ ] **Tool Execution Policy**: 프로덕션 레포지토리에서 `always-proceed` 대신 `proceed-in-sandbox` 또는 `request-review`가 기본값인가?
- [ ] **Non-Workspace File Access**: 워크스페이스 외부 파일 접근이 `ask` 또는 `deny`로 제한되어 있는가?
- [ ] **Internet Access Policy**: 외부 네트워크 호출이 허용 도메인(Browser Allowlist) 및 승인 정책으로 통제되는가?
- [ ] **SDK 최소 권한**: `LocalAgentConfig` 생성 시 읽기 전용 분석 파이프라인에는 `capabilities=CapabilitiesConfig()`(쓰기 권한)를 생략했는가?

## 2. 병렬 격리 및 변경 무결성 (Isolation & Integrity)
- [ ] **Git Worktree 정책**: 다수 워커가 동시 편집할 때 `workspace="branch"` 또는 `"share"`를 강제하는가?
- [ ] **Land-Before-Kill 준수**: 워커 종료(`kill`) 전 패치/커밋을 메인 작업본에 병합하고 테스트를 통과했는가?
- [ ] **Pre/Post Hooks**: `.agents/hooks.json`으로 위험 명령 차단 및 편집 후 자동 구문/테스트 검증이 걸려 있는가?

## 3. 비용·지연 및 감사 추적성 (Cost, Latency & Audit)
- [ ] **모델 티어링 강제**: 대량 Fan-out 탐색·분류에는 `flash` / `flash_lite`를, 고난도 설계·검증에만 `pro`를 배정했는가?
- [ ] **폴링 금지 준수**: 서브에이전트 대기 시 `sleep` 폴링 루프를 쓰지 않고 Reactive Wakeup을 활용하는가?
- [ ] **Schema 계약 검증**: `run_workflow` 출력이 JSON `schema`로 강제되어 다운스트림 파싱 오류를 원천 차단하는가?
- [ ] **감사 로그 보존**: `transcript.jsonl` / `transcript_full.jsonl` 및 SDK `response.tool_calls` 이벤트가 보안 감사 스토리지에 기록되는가?
- [ ] **인간 승인 게이트(HITL)**: 프로덕션 배포·DB 마이그레이션·시크릿 변경 전 사람 승인 단계가 존재하는가?
