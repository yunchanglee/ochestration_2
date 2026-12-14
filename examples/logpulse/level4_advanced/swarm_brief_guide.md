# Level 4 (고급) `/swarm` 멀티 워커 협업 실습 가이드

> **중요 규칙**: `/swarm` 도구는 사용자가 직접 `/swarm` 슬래시 커맨드를 입력해 스웜 세션을 시작했을 때만 사용합니다. 아래 프롬프트를 그대로 입력해 스웜을 시작하세요.

---

## Lab 4-1. LogPulse 2.0 기능 확장을 위한 4인 스웜 편대 실행

`examples/logpulse` 워크스페이스에서 다음 프롬프트를 입력합니다.

```text
/swarm
LogPulse 프로젝트(`examples/logpulse`)를 v0.2로 업그레이드하자.
너는 Coordinator로서 전체 작업을 조율하고, 아래 3명의 워커를 구성해 병렬로 진행한 뒤 최종 병합 및 테스트까지 완료해줘.

1. `worker-jsonl` (workspace="branch"):
   - `src/logpulse/parser.py`를 확장해 일반 key=value 로그뿐만 아니라 JSONL(`{"timestamp":..., "level":..., "service":...}`) 포맷도 자동 감지해 파싱하도록 구현.
   - 관련 단위 테스트를 `tests/test_logpulse.py`에 추가.

2. `worker-rules` (workspace="branch"):
   - `src/logpulse/analyzer.py`에 보안/장애 이상 탐지 룰 엔진 추가:
     (a) 동일 경로 연속 401/403 3회 이상 시 `BRUTE_FORCE_SUSPECTED` 경보
     (b) `Bearer ` 또는 이메일 민감정보 마스킹 함수 `mask_sensitive_text()` 적용
   - 관련 단위 테스트 추가.

3. `verifier` (workspace="inherit", model="pro"):
   - 두 워커가 작업을 마치고 보고하면, 적대적 검증자(Adversarial Verifier)로서 엣지 케이스(깨진 JSON 라인, 빈 파일, 마스킹 누락, 기존 테스트 회귀)를 공격적으로 테스트하고 diff를 감사.

모든 작업은 Coordinator가 메인 작업본에 병합(Land)하고 `PYTHONPATH=src python3 -m unittest discover -s tests -v` 통과를 확인한 뒤에만 워커를 kill 해줘.
```

---

## Lab 4-2. Swarm Board 관측 및 제어 포인트

실습 진행 중 아래 제어 기법을 확인합니다.

| 관측/제어 동작 | 방법 | 확인 포인트 |
| :--- | :--- | :--- |
| **Swarm Board 열기** | `/swarm board` 또는 `Alt + S` (Desktop App) | Live Feed(메시지 보드), Members Roster(상태: `working`/`waiting`), Graph Replay |
| **상태 점검** | Coordinator가 `swarm(action="status")` 실행 | 유휴 워커가 `waiting` 상태에서 토큰 비용 0으로 대기하는지 확인 |
| **모델 핫스왑** | 쿼터 부족 시 `swarm(action="model", name="worker-jsonl", model="flash")` | 워커를 `kill`하지 않고 기존 대화 컨텍스트를 유지한 채 모델만 교체 |
| **안전한 종료** | 병합 및 테스트 완료 후 `swarm(action="kill", name="...")` | `branch` 워크스페이스가 삭제되기 전에 변경 사항이 메인에 반영되었는지 확인 |
