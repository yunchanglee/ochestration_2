---
trigger: always_on
description: LogPulse Python 코딩 표준 및 보안/테스트 규칙
---

# Python Style & Safety Rules

- 모든 새 모듈 상단에 `from __future__ import annotations`를 선언합니다.
- 함수 길이는 가급적 40줄 이하로 유지하고, 예외 입력(`None`, 빈 문자열, 잘못된 숫자)은 조기 반환(Early Return)으로 처리합니다.
- 파일 입출력 시 반드시 `encoding="utf-8"`을 명시합니다.
- `eval`, `exec`, `shell=True` 사용을 금지합니다.
