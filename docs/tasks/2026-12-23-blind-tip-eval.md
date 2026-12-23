# Task: Neon·Claude 팁 초안 사람 블라인드 비교 준비

상태: `IN_PROGRESS / PASS / PENDING` — 도구 완성, 실제 생성·선택은 Owner 맥에서 할 차례
근거 지시: 2026-12-23 프로젝트 설정 카드의 작업을 Owner 가 시작함(작업 문구는 에이전트가 쓴 것이라 `docs/decisions/`에 원문으로 두지 않음). 범위: 비교 도구·사용법·PR 생성. 병합은 Owner.
브랜치: `claude/project-thread-dkgkls`, 기준 커밋 6c75b12

## 결과

- `scripts/blind_tip_eval.py`(generate / vote / report), `tests/test_blind_tip_eval.py`, 사용법 [../BLIND_TIP_EVAL.md](../BLIND_TIP_EVAL.md).
- 11-22 평가 스크립트(`tip_eval.py`, `judge.py`, `pair.py`)는 세션 임시 폴더에 있어 저장소에 남아 있지 않다. 재사용하지 못하고 새로 썼다.
- 초안은 앱의 `GrokClient.generate_ideas`를 그대로 부른다. 기존 파일은 고치지 않았다.
- 금지 범위: X 게시, 야간 배치 엔진 변경. 둘 다 하지 않았다.

## 검증

- `python -m pytest -q`(클라우드 컨테이너, Python 3.13): 737 passed, 3 skipped, 1 failed. 실패는 `test_tunnel_path[claude]`로, 컨테이너의 claude 설치 위치가 `tunnel_watch.sh` PATH 밖이라 나며 변경 전에도 같았다.
- 가짜 `agy`·`claude` 실행 파일로 generate → vote → 이어하기 → report 확인. 실제 CLI 호출은 `NOT_RUN`.

## 주의

- 맥의 main 에 push 되지 않은 커밋이 있다고 전달받았다(날조 가드, 야간 팁 끄기 D-013. `UNVERIFIED`, 이 브랜치에서는 볼 수 없음). 비교는 그 코드가 들어간 상태에서 해야 의미가 있다. 결과에 생성 당시 커밋이 남는다.
- 야간 팁이 꺼져 있다면 이 비교는 야간 배치 엔진이 아니라 사이드바에서 어떤 엔진을 고를지에 대한 근거다.

## 다음 작업

- 맥의 main 이 올라오면 이 브랜치에 합쳐 테스트를 다시 돌린다.
- Owner: 병합 후 맥에서 `generate` → `vote` → `report`.
