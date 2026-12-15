---
name: log-triage
description: >-
  LogPulse CLI를 실행해 서비스 장애 로그를 분석하고 근본 원인(DB 타임아웃,
  브루트포스 인증 실패, SQL 인젝션 시도, 지연 스파이크)을 3단계로 진단하는 표준 장애 대응 절차.
---

# Log Triage Runbook (장애 로그 분석 절차)

사용자가 서비스 로그 분석이나 장애 원인 파악을 요청하면 아래 절차를 순서대로 수행합니다.

## Step 1: LogPulse CLI 정량 분석 실행
터미널에서 LogPulse CLI를 JSON 모드로 실행하여 기본 통계를 수집합니다.
```bash
PYTHONPATH=src python3 -m logpulse.cli <logfile> --slow-ms 1000 --json
```

## Step 2: 3대 위험 패턴 교차 점검
원본 로그 파일을 읽어 아래 3가지 이상 징후를 추가로 확인합니다.
1. **연쇄 장애 (Cascading Failure)**: 특정 시간대에 `500/502/504` 에러와 `latency_ms >= 2000`이 동시에 집중되는 서비스 식별
2. **보안 위협 (Security Anomalies)**: 동일 경로에 대한 반복 `401/403` (브루트포스), `' OR 1=1` 등의 SQLi 패턴, 로그 내 노출된 토큰(`Bearer ...`) 탐지
3. **파싱 누락 (Malformed Lines)**: 파서가 건너뛴 줄의 원인과 데이터 유실 여부 확인

## Step 3: 구조화 장애 보고서 출력
- **심각도(Severity)**: CRITICAL / HIGH / MEDIUM
- **영향받은 서비스 및 시간대**
- **근본 원인 가설 및 즉시 조치 권고사항**
