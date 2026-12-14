# LogPulse 병렬 서브에이전트 통합 감사 리포트 (기대 출력 예시)

> 본 문서는 Lab 2-1 실행 시 3개의 전문 서브에이전트(Security / Performance / Test Coverage)가 반환한 결과를 메인 오케스트레이터가 통합한 예시입니다.

## 1. 종합 요약

| 영역 | 담당 에이전트 | 모델 티어 | 심각도 | 핵심 발견 건수 |
| :--- | :--- | :--- | :---: | :---: |
| 보안 감사 | Security Auditor | `flash` | HIGH | 3건 |
| 성능 분석 | Performance Analyst | `flash` | MEDIUM | 2건 |
| 테스트 커버리지 | Test Coverage Reviewer | `flash_lite` | MEDIUM | 4건 |

---

## 2. 영역별 상세 결과

### A. Security Auditor (`src/logpulse/analyzer.py`, `sample_logs/app_sample.log`)
1. **[HIGH] 민감 토큰 평문 노출**: `app_sample.log` 4번째 줄의 `Bearer sk-live-9988776655`가 마스킹 없이 CLI/JSON 리포트에 출력될 수 있음.
2. **[MEDIUM] PII(이메일) 노출 위험**: `user=alice@example.com` 등 사용자 이메일이 JSON 출력 시 그대로 직렬화됨.
3. **[LOW] 로그 인젝션 방어 미흡**: `msg` 내 개행 문자나 제어 문자 이스케이프 처리가 없음.

### B. Performance Analyst (`src/logpulse/parser.py`, `src/logpulse/analyzer.py`)
1. **[MEDIUM] 메모리 일괄 적재**: `parse_file()`이 모든 `LogEntry`를 메모리의 `List`로 적재해 수 GB 로그 처리 시 OOM 위험. 제너레이터(`Iterator[LogEntry]`) 도입 권장.
2. **[LOW] `shlex.split` 오버헤드**: 단순 `key=value` 로그에 대해 `shlex.split`을 매 줄 호출하는 비용이 정규식 기반 파서보다 높음.

### C. Test Coverage Reviewer (`tests/test_logpulse.py`)
1. 빈 파일(`0 bytes`) 입력 시 `error_rate_pct == 0.0`, `p95_latency_ms == 0.0` 검증 테스트 누락
2. 닫히지 않은 따옴표(`msg="unclosed`)로 인한 `shlex` `ValueError` 예외 처리 테스트 누락
3. CLI `--json` 플래그 및 존재하지 않는 파일 경로(exit code `1`) 통합 테스트 누락
4. `status >= 500`이면서 `level == "INFO"`인 경계 조건 테스트 누락
