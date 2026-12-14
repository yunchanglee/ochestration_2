# Level 2 (초급) 서브에이전트 & 격리 워크스페이스 실습 프롬프트

이 실습에서는 단일 에이전트로 처리할 때 발생하는 컨텍스트 오염과 순차 지연을 해결하기 위해,
전문 서브에이전트들을 병렬로 호출하고 `workspace="branch"`로 코드 충돌 없이 수정합니다.

---

## Lab 2-1. 읽기 전용 3인 전문 서브에이전트 병렬 감사 (Read-Only Fan-out)

아래 프롬프트를 Antigravity CLI(`agy`) 또는 Antigravity 2.0 Chat Canvas에 입력합니다.

```text
LogPulse 프로젝트(`src/logpulse/` 및 `sample_logs/app_sample.log`)에 대해 다음 3명의 읽기 전용 서브에이전트를 동시에 병렬 실행(invoke_subagent)해 감사해줘.
각 서브에이전트는 서로의 컨텍스트를 오염시키지 말고, 완료 후 핵심 발견 사항만 요약해 보고하도록 해줘.

1. Security Auditor (Model: flash):
   - 민감정보 노출(Bearer 토큰, 이메일 평문 출력), 로그 인젝션, 입력 검증 취약점 점검
2. Performance Analyst (Model: flash):
   - `parse_file` 대용량 파일 메모리 사용(전체 리스트 적재 vs 제너레이터), `_percentile` 계산, O(N) 최적화 포인트 점검
3. Test Coverage Reviewer (Model: flash_lite):
   - `tests/test_logpulse.py`에서 누락된 엣지 케이스(빈 파일, 잘못된 `--slow-ms`, 인용부호 미종료 로그, 0ms 지연 등) 목록 추출

세 에이전트가 모두 완료되면 결과를 종합해 `audit_summary.md` 표 형태로 보고해줘.
```

---

## Lab 2-2. `define_subagent` + `workspace="branch"` 격리 병렬 구현

읽기 전용 감사 결과를 바탕으로, 이번에는 두 명의 쓰기 가능 서브에이전트에게 서로 다른 기능 구현을 병렬 위임합니다.

```text
다음 순서대로 서브에이전트를 정의하고 격리된 브랜치 워크스페이스에서 병렬 실행해줘.

1. `define_subagent`로 `EnableWriteTools=True`인 `logpulse-developer` 타입을 정의해줘.
2. 아래 두 작업을 `workspace="branch"`로 동시에 `invoke_subagent` 해줘:
   - Worker A (Role: "Security Masking Dev"): `analyzer.py`의 `critical_messages` 생성 시 Bearer 토큰(`sk-...`)과 이메일을 마스킹(`***`)하는 기능과 테스트 추가
   - Worker B (Role: "Streaming Parser Dev"): `parser.py`에 대용량 파일을 줄 단위로 스트리밍하는 `iter_parse_file()` 제너레이터 함수와 테스트 추가
3. 두 서브에이전트가 완료되면 각각의 변경 diff/패치를 확인해 현재 워크스페이스에 안전하게 통합하고, `PYTHONPATH=src python3 -m unittest discover -s tests -v` 실행 후 `manage_subagents(Action="kill_all")`로 정리해줘.
```

---

## Lab 2-3. `send_message`를 활용한 서브에이전트 재활용

이미 완료된 서브에이전트를 새로 띄우지 않고 기존 대화 컨텍스트를 이어서 추가 지시합니다.

```text
방금 만든 Security Masking Dev 서브에이전트의 `conversationId`로 `send_message`를 보내서,
"Bearer 토큰 외에 `password=` 또는 `api_key=` 패턴도 마스킹 규칙에 포함했을 때 정규식 성능 영향이 없는지 추가 검토해줘"라고 요청해줘.
```
