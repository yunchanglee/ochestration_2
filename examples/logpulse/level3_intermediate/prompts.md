# Level 3 (중급) `run_workflow` & `schedule` 따라하기 실습 프롬프트

---

## Lab 3-1. 다중 파일 Fan-out 코드 리뷰 워크플로우 실행

Antigravity에게 `examples/logpulse/level3_intermediate/workflow_code_review.py`를 `run_workflow` 도구로 실행하도록 지시합니다.

```text
`run-workflow` 스킬 규격에 따라 `examples/logpulse/level3_intermediate/workflow_code_review.py`를
`run_workflow` 도구로 실행해줘.
Cwd는 `<repo-root>/examples/logpulse`로 지정하고,
Args는 `{"target_dir": "src/logpulse"}`로 전달해줘.
완료되면 각 파일의 위험도와 발견 이슈를 요약 표로 보여줘.
```

---

## Lab 3-2. Stateful Reviewer + Pipeline 검증 워크플로우 실행

`workflow_fix_verify.py`는 동일한 리뷰어 컨텍스트(`reviewer = agent(...)`)를 2개 턴에 걸쳐 유지하고, `trajectory()`로 직전 에러 이력을 수집합니다.

```text
`examples/logpulse/level3_intermediate/workflow_fix_verify.py`를 `run_workflow`로 실행해줘.
(Cwd: `<repo-root>/examples/logpulse`)
실행 완료 후 `Logs:`와 `Output:`을 분석해, reviewer가 Turn 1과 Turn 2에서 일관된 기준을 유지했는지 설명해줘.
```

---

## Lab 3-3. `schedule` 도구를 이용한 주기적 로그 헬스체크 & 조건부 타이머

```text
1) Cron 스케줄 예제:
   매주 평일 오전 9시(`0 9 * * 1-5`)마다 `examples/logpulse/sample_logs/app_sample.log`에 대해
   LogPulse CLI를 실행해 에러율이 10%를 초과하면 보고하도록 `schedule` 도구를 설정하는 방법을 예시로 보여줘. (테스트 후에는 manage_task로 즉시 취소해줘)

2) 조기 깨우기 타이머(TimerCondition) 개념:
   장시간 서브에이전트 작업에 대해 `DurationSeconds=120`, `TimerCondition="any"`로 타임아웃 워치독을 거는 패턴을 설명해줘.
```
