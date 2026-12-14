# LogPulse — Antigravity Orchestration 점진 확장 실습 프로젝트

**LogPulse**는 마이크로서비스 애플리케이션 로그를 파싱하고 지연 시간·오류율·이상 징후를 분석하는 Python 3 기반 경량 CLI 및 라이브러리입니다. 외부 서드파티 패키지 없이 Python 표준 라이브러리만으로 즉시 실행할 수 있도록 설계되었습니다.

---

## 1. 빠른 실행 및 테스트

프로젝트 루트(`examples/logpulse`)에서 실행합니다.

```bash
# 1) 단위 테스트 실행
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 2) 샘플 로그 분석 실행 (텍스트 리포트)
PYTHONPATH=src python3 -m logpulse.cli sample_logs/app_sample.log --slow-ms 1000

# 3) JSON 포맷 출력
PYTHONPATH=src python3 -m logpulse.cli sample_logs/app_sample.log --json

# 4) Level 4 SDK 오케스트레이터 시뮬레이션(--dry-run)
python3 level4_advanced/sdk_orchestrator.py --dry-run sample_logs/app_sample.log
```

---

## 2. 레벨별 실습 로드맵

| 단계 | 디렉토리 | 핵심 학습 주제 | 주요 실습 내용 |
| :--- | :--- | :--- | :--- |
| **기초 (Level 1)** | `level1_foundation/` | Plan-Execute, Rules, Skills, Hooks | `AGENTS.md` 규칙 적용, `log-triage` 스킬을 통한 장애 분석, Plan 모드 리팩토링 |
| **초급 (Level 2)** | `level2_beginner/` | Subagents, Worktree 격리, Model Tiering | 보안/성능/테스트 3인 병렬 감사, `workspace="branch"` 병렬 기능 수정 및 병합 |
| **중급 (Level 3)** | `level3_intermediate/` | `run_workflow`, JSON Schema, `trajectory`, `schedule` | 다중 파일 Fan-out 코드 리뷰, Stateful 수정-재검증 루프, 크론 헬스체크 |
| **고급 (Level 4)** | `level4_advanced/` | `/swarm`, Python SDK, 프로덕션 거버넌스 | Coordinator+Workers+Verifier 스웜 협업, `google-antigravity` SDK 연동 |

---

## 3. 의도된 개선 포인트 (실습 과제용)

초기 코드베이스(`src/logpulse/`)는 기본 기능과 테스트가 통과하지만, 교육 실습을 위해 아래와 같은 개선 여지를 의도적으로 남겨두었습니다.

1. **문서화 & 타입 힌트**: 일부 함수에 상세 docstring이 누락되어 있습니다 (`level1_foundation`에서 Rules로 보완).
2. **보안/민감정보 마스킹**: 샘플 로그의 Authorization 토큰/이메일 등이 요약 출력에 노출될 위험이 있습니다 (`level2_beginner` 보안 감사에서 탐지).
3. **JSONL 로그 미지원**: 현재 공백 기반 key=value 텍스트 로그만 파싱합니다 (`level4_advanced` 스웜 워커 1이 확장).
4. **고급 이상 탐지 룰 부재**: 연속 5xx 스파이크나 브루트포스 인증 실패 패턴 경보 기능이 없습니다 (`level4_advanced` 스웜 워커 2가 확장).
