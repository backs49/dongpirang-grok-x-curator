# Task: X 중복 발행 위험 고치기

상태: `DONE / PASS / PENDING` (병합 승인 대기). 결정: [D-014](../DECISIONS.md)
근거 지시: Owner가 2026-12-23 프로젝트 설정 카드에서 이 작업을 시작함. 카드 문구는 에이전트가 썼고 범위는 테스트·수정·PR 생성까지, 병합은 Owner.
브랜치: `claude/project-thread-gc3t59` · 기준 커밋: 6c75b12, 이후 main e09c043 병합

## 다음 작업

1. Owner가 PR을 검토하고 병합한다.

## 결과

- `publisher.py`: 올라가지 않은 것이 확실한 실패를 `PostNotSentError`로 구분.
- `scripts/publish_worker.py`: 그 예외만 `approved`로 되돌리고 나머지는 `error` + `publish_outcome_unknown`.
- 기존 테스트 1건의 기대값을 바꿨다: 예상 못 한 예외(`RuntimeError`)는 이제 재시도가 아니라 `error`.

## 검증

- 수정 전: 결과 불명 7가지 경우 모두 워커 두 번 실행에 발행 요청 2회(실패 확인). 수정 후 1회.
- main e09c043에서도 같은 7가지 경우가 그대로 재현됐다. 병합 후 다시 1회.
- HTTP는 전부 가짜. 실제 X 호출은 하지 않았다(`NOT_RUN`).
- 전체 테스트 결과와 환경 우회는 PR 본문에 있다.

## 남은 점

- `error`로 멈춘 글은 화면의 "실패" 탭에만 보이고 텔레그램 알림은 없다.
- PROJECT_STATE는 병합 후 기준 브랜치에서 다시 확인하고 갱신한다.
