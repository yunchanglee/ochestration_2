# Level 1 (기초) 따라하기 실습 프롬프트 모음

실습 전 준비: `examples/logpulse` 디렉토리로 이동한 뒤 Antigravity CLI(`agy`) 또는 Antigravity IDE를 실행합니다.

---

## Lab 1-1. Plan Mode 기반 코드 탐색 및 리팩토링
아래 프롬프트를 입력해 **Plan Mode**로 먼저 계획을 세우고 승인한 뒤 실행합니다.

```text
/plan
LogPulse 프로젝트의 `src/logpulse/parser.py`와 `src/logpulse/analyzer.py`를 읽고,
현재 코드에서 개선해야 할 점(타입 힌트, docstring, 예외 처리, 테스트 보강)을 정리해줘.
계획이 승인되면 외부 라이브러리 추가 없이 리팩토링을 수행하고 단위 테스트를 통과시켜줘.
```

---

## Lab 1-2. Rules 적용 실습 (`AGENTS.md` & `.agents/rules/`)
1. `level1_foundation/AGENTS.md`와 `level1_foundation/.agents/` 폴더를 `examples/logpulse/` 루트로 복사합니다.
   ```bash
   cp level1_foundation/AGENTS.md .
   cp -r level1_foundation/.agents .
   ```
2. 새 대화를 시작하고 아래 프롬프트를 실행하여 규칙이 자동 반영되는지 확인합니다.
```text
@src/logpulse/analyzer.py 에 로그 내 민감정보(Bearer 토큰, 이메일)를 마스킹하는 `mask_sensitive_text(text: str) -> str` 함수를 추가하고 단위 테스트를 작성해줘.
```
3. 확인 포인트:
   - `from __future__ import annotations` 및 Google-style docstring이 포함되었는가?
   - `unittest`가 자동 실행되어 PASS 되었는가?

---

## Lab 1-3. Progressive Disclosure Skill 실습 (`log-triage`)
1. 아래 프롬프트를 입력해 `.agents/skills/log-triage/SKILL.md`가 동적으로 활성화되는지 확인합니다.
```text
@sample_logs/app_sample.log 파일에서 발생한 서비스 장애와 보안 이상 징후를 분석해줘.
```
2. 확인 포인트:
   - 에이전트가 `log-triage` 스킬을 읽고 Step 1(`logpulse.cli --json`), Step 2(연쇄 장애·브루트포스·SQLi·토큰 노출·malformed 점검), Step 3(심각도별 보고서) 순서로 응답하는지 확인합니다.
