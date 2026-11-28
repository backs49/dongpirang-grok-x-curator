# 카드 C · 하루 한 장면

진행 `DONE` · 검증 `PASS` · 승인 `PENDING`

- 짧은 원문을 보이스 카드 없이 low effort로 다듬는다. 설계 5절 가드가 새 숫자나 이름, 허용량을 넘는 새 낱말을 발견하면 원문을 돌려준다. 한글 이름과 짧은 경험은 설계에서 정한 낱말·길이 한도의 적용을 받는다.
- NiceGUI 3.15.0에서 원문과 다듬은 글을 비교하고, 고른 글을 `retrospective` 초안으로만 저장한다. 데모는 공백만 정리한다. 사진은 로컬 `content_queue/media/`에 저장하고, 초안의 `media_paths`에 경로를 남긴다. 기존 `.gitignore`의 `content_queue/` 규칙이 사진 폴더까지 포함한다.
- 사진 초안은 발행 탭에서 X 작성 화면과 수동 발행 기록을 제공한다. 예약이 이미 된 사진 글도 슬롯이 도래하면 워커가 건너뛴다. Live에서는 `error_reason=media_manual`로 표시하고 dry-run에서는 해당 글의 상태를 유지한다.
- `fabrication_guard.py`는 베이스에 없어서 설계 5절의 코드 블록을 그대로 복사했다. 파일의 바이트 일치를 확인했다. 내 글 탭과 작업 등록은 카드 A 병합 뒤 연결된다.

## 검증

- `../../venv/bin/python -m pytest -q` · 747 passed. 작업 트리에 `venv/`가 없어 conductor가 지정한 저장소의 가상환경을 사용했다.
- AGENTS.md의 컴파일 스모크 명령에 카드 C의 새 모듈과 변경 모듈을 추가해 실행했다. `git diff --check`도 통과했다.
- NiceGUI 사용자 시뮬레이션, 임시 큐·사진 폴더, 가짜 provider와 publisher로 검증했다. 실제 휴대폰 브라우저의 레이아웃과 X 수동 게시 동작은 확인하지 않았다.

커밋은 ai-fleet에 맡긴다. 제안 제목은 ‘하루 한 장면 초안과 사진 수동 발행’이다.
