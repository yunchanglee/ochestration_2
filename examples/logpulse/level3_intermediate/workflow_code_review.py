"""Antigravity `run_workflow` Lab 3-1: LogPulse 다중 파일 Fan-out 코드 리뷰 워크플로우.

주의: 이 스크립트는 일반 `python3` 직접 실행용이 아니라 Antigravity의
`run_workflow` 도구(ScriptPath)를 통해 실행하는 워크플로우 스크립트입니다.
(`phase`, `agent`, `parallel`, `log`, top-level `await` 프리미티브 사용)
"""

import json

# 1단계: 대상 Python 파일 목록 탐색 (JSON Schema로 출력 형식 강제)
phase("Discover")
target_root = args.get("target_dir", "src/logpulse") if "args" in globals() else "src/logpulse"

files = await agent(
    (
        f"'{target_root}' 디렉토리 아래에 있는 모든 .py 파일 경로를 찾아서 "
        "__init__.py를 제외한 경로 문자열 배열로만 반환하라."
    ),
    schema={
        "type": "array",
        "items": {"type": "string"},
    },
    role="Discover target Python files",
    model="flash_lite",
)

log(f"발견된 리뷰 대상 파일 ({len(files)}개): {files}")

# 2단계: 발견된 파일별 병렬 Fan-out 정적 리뷰 (각 에이전트 격리 실행)
phase("Parallel Code Review")
review_schema = {
    "type": "object",
    "properties": {
        "file": {"type": "string"},
        "risk_level": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
        "issues": {
            "type": "array",
            "items": {"type": "string"},
        },
        "summary": {"type": "string"},
    },
    "required": ["file", "risk_level", "issues", "summary"],
}

reviews = await parallel(
    files,
    lambda filepath: agent(
        (
            f"파일 `{filepath}`를 읽고 다음 3가지 관점에서 코드 리뷰를 수행하라:\n"
            "1) 타입 힌트 및 docstring 누락\n"
            "2) 예외 처리 및 엣지 케이스 결함\n"
            "3) 보안/민감정보 노출 또는 성능 병목\n"
            "발견 사항을 지정된 JSON 스키마로 finish 도구에 전달하라."
        ),
        schema=review_schema,
        role=f"Review {filepath}",
        model="flash",
    ),
)

# 3단계: 결과 집계 및 고위험 항목 필터링
phase("Aggregate Report")
high_risk = [r for r in reviews if r["risk_level"] == "HIGH"]
log(f"리뷰 완료: 총 {len(reviews)}개 파일 중 HIGH 위험 {len(high_risk)}건")

print(json.dumps({"total_files": len(reviews), "reviews": reviews}, indent=2, ensure_ascii=False))
