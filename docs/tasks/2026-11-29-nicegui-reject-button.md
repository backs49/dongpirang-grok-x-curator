# 2026-11-29 NiceGUI 발행 화면 반려 버튼

상태: DONE / PASS / APPROVED (Owner 지시 원문: [decisions](../decisions/2026-11-29-nicegui-reject-button.md))

- 변경: `workspace_ui/publish.py` — `reject_publish_draft`(초안 상태에서만 `content_queue.reject_draft` 호출: status=rejected, slot=None), `undo_reject_draft`(rejected → draft). 초안 탭 카드 오른쪽 아래 작은 글자 버튼 '반려', 반려 직후 초안 탭 위에 '반려했어요 · 되돌리기' 한 줄(필터를 바꾸면 사라짐). 예약·발행된 글은 이 화면에서 반려하지 않는다(8501은 approved도 반려 가능 — 그 경우는 8501에서).
- 문구: `publish_reject_cta`, `publish_rejected_notice`, `publish_undo_reject` (ko/en/ja).
- 시험: `tests/test_workspace_publish.py` 5개 추가. 전체 `venv/bin/python -m pytest -q` → 795 passed (`TEST`).
- 8501의 나머지 기능은 그대로 둔다.
