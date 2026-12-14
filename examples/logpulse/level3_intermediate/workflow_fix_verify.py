"""Antigravity `run_workflow` Lab 3-2 & 3-3: Stateful 리뷰어 + 수정 + 재검증 파이프라인.

특징:
1) `reviewer = agent(...)`로 대화 컨텍스트를 유지하는 Evaluator-Optimizer 루프 구현
2) `trajectory()`를 통해 이전 대화의 실패한 `run_command` 출력을 참조해 디버깅 컨텍스트 전달
3) `workspace="branch"` 사용 시 에피머럴 삭제 전 패치/요약을 반환받도록 설계
"""

# 1단계: 과거 대화 스텝에서 최근 실패한 명령 로그 마이닝 (Lab 3-3 연계)
phase("Inspect Recent Failures")
recent_cmds = await trajectory(tools=["run_command"], last=10)
failed_outputs = [
    s.output[:1500]
    for s in recent_cmds
    if s.status == "ERROR" and s.output
]
log(f"최근 실패한 명령 이력 {len(failed_outputs)}건 감지")

# 2단계: 컨텍스트를 유지하는 시니어 리뷰어 에이전트 정의 (await 하지 않고 호출)
phase("Initial Audit (Stateful Reviewer)")
reviewer = agent(
    (
        "당신은 LogPulse 프로젝트의 엄격한 시니어 Python 코드 리뷰어입니다. "
        "외부 라이브러리 추가 없이 표준 라이브러리만 허용합니다."
    ),
    role="Stateful Senior Reviewer",
    model="pro",
)

issue_list_schema = {
    "type": "array",
    "items": {"type": "string"},
}

history_note = (
    f"\n참고할 최근 실패 출력:\n{failed_outputs[-1]}" if failed_outputs else ""
)

defects = await reviewer(
    (
        "src/logpulse/parser.py와 src/logpulse/analyzer.py에서 "
        "가장 우선적으로 개선해야 할 결함 또는 누락된 docstring/예외 처리 항목을 최대 3개까지 "
        "간결한 작업 지시문 문자열 배열로 추출하라." + history_note
    ),
    schema=issue_list_schema,
)
log(f"추출된 개선 과제 ({len(defects)}건): {defects}")

# 3단계: 각 결함을 순차 pipeline(또는 branch 격리 병렬)으로 패치 제안 생성
phase("Propose Patches")
patch_schema = {
    "type": "object",
    "properties": {
        "defect": {"type": "string"},
        "proposed_change": {"type": "string"},
        "test_idea": {"type": "string"},
    },
    "required": ["defect", "proposed_change", "test_idea"],
}

# branch 워크스페이스는 종료 시 자동 삭제되므로, 수정 제안/패치 텍스트를 finish로 반환
proposals = await pipeline(
    defects,
    lambda d: agent(
        (
            f"다음 개선 과제를 해결하기 위한 구체적 코드 변경안과 테스트 아이디어를 작성하라.\n"
            f"과제: {d}\n"
            "파일을 직접 덮어쓰기 전에, 변경 요약과 핵심 코드 스니펫을 JSON으로 반환하라."
        ),
        schema=patch_schema,
        role="Patch Designer",
        model="flash",
        workspace="inherit",
    ),
)

# 4단계: 동일한 reviewer 인스턴스가 1턴의 기준을 기억한 상태로 최종 적정성 검증
phase("Verify Proposals (Same Context)")
verdict_schema = {
    "type": "object",
    "properties": {
        "approved": {"type": "boolean"},
        "feedback": {"type": "string"},
    },
    "required": ["approved", "feedback"],
}

verdict = await reviewer(
    (
        f"앞서 당신이 지적한 결함들에 대해 다음 개선안이 제출되었다:\n{proposals}\n"
        "모든 결함이 표준 라이브러리 원칙과 테스트 가능성을 해치지 않고 해결되는지 판정하라."
    ),
    schema=verdict_schema,
)

del reviewer  # 컨텍스트 유지 에이전트 명시적 종료
log(f"최종 검증 결과: approved={verdict['approved']} | {verdict['feedback']}")
print(verdict)
