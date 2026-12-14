# LogPulse Project Instructions (AGENTS.md)

이 프로젝트는 Python 표준 라이브러리만을 사용하는 경량 로그 분석 CLI 도구입니다.

## 필수 준수 규칙
1. **외부 의존성 금지**: `pyproject.toml`의 `dependencies = []` 원칙을 유지하며, 표준 라이브러리만 사용합니다.
2. **타입 힌트 및 Docstring**: 모든 public 함수와 클래스에는 Python 타입 어노테이션과 간결한 Google-style docstring을 작성합니다.
3. **민감정보 마스킹**: 로그 메시지나 사용자 필드를 출력할 때 `Bearer <token>` 또는 이메일 주소가 평문 노출되지 않도록 주의합니다.
4. **변경 후 필수 검증**: 코드를 수정한 뒤 반드시 아래 명령어로 단위 테스트가 모두 통과하는지 확인합니다.
   `PYTHONPATH=src python3 -m unittest discover -s tests -v`
