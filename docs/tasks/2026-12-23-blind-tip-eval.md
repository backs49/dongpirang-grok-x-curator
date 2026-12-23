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

- 새 main(e09c043)을 합친 뒤 전체 테스트(클라우드 컨테이너, Python 3.13, 4개로 나눠 병렬): 814개 중 810 passed, 3 skipped, 1 failed. NiceGUI 임시 파일 경고(pytest.ini 에 적힌 기존 문제)로 3건이 병렬 실행에서 떨어졌고 해당 파일만 단독 재실행해 63 passed. 남은 실패는 `test_tunnel_path[claude]`로, 컨테이너의 claude 설치 위치가 `tunnel_watch.sh` PATH 밖이라 나며 변경 전에도 같았다.
- 가짜 `agy`·`claude` 실행 파일로 generate → vote → 이어하기 → report 확인. 실제 CLI 호출은 `NOT_RUN`.

## 새 main(e09c043)과의 관계

- 2026-12-23 맥의 커밋 12개가 push 되어 이 브랜치에 합쳤다. 충돌 없음.
- 야간 팁은 기본으로 꺼져 있다(D-013). 이 비교는 야간 배치 엔진이 아니라 앱에서 팁을 직접 만들 때 어떤 엔진을 고를지에 대한 근거다.
- `fabrication_guard`는 주인 원문과 대조하는 답글→원글, 글 다듬기에만 걸린다. 키워드만 받는 `generate_ideas`에는 걸리지 않아서, 비교하는 초안은 앱의 팁과 똑같이 가드 없이 나온다. 지어낸 경험은 사람이 표시한다.

## 다음 작업

- Owner: 병합 후 맥에서 `generate` → `vote` → `report`.
