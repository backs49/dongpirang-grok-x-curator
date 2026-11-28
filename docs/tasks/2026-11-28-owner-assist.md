# Task: 주인의 글을 거드는 방향 전환

상태: `DONE / PASS / APPROVED` — main 92e948b(ff-only), `venv/bin/python -m pytest -q` 790 passed (2026-11-28)
근거 지시: [../decisions/2026-11-28-owner-assist-direction.md](../decisions/2026-11-28-owner-assist-direction.md)

## 진행 방식

ai-fleet-conductor(dongpirang-curator)로 설계 1건 → 구현 병렬 → fleet/owner-assist에 merge → 지휘 세션이 검토 후 main에 ff-only.

## 기록

- 설계 st-20261128-113539-30126b(claude, 17분) 완료 → fleet/owner-assist.
- A st-20261128-115332-d9fbec(codex) 완료·merge. B st-20261128-115343-e9e66f(codex) failed(기존 시험 단정과 충돌) → 이어 고치기 st-20261128-120439-df02a8 완료·merge. C st-20261128-115353-015a34(grok 오류 → codex) 완료·merge. 목표 브랜치 pytest 통과.
- 화면 확인(:8090, 데모 엔진, 검토 worktree): 세 기능 동작. 발견: 발행 탭이 탭 전환 시 목록을 다시 읽지 않음(기존 동작) → st-20261128-122512-03ff8f. iPhone `.jpeg` 사진 거부 → st-20261128-122036-b54b71(문서 D와 함께).
- 후속 st-20261128-122036-b54b71(.jpeg 수정 + 문서 D), st-20261128-122512-03ff8f(발행 탭 진입 시 목록 갱신) 완료·merge. main ff-only 92e948b, 790 passed, compile smoke 통과.
- 화면 사진: 세션 scratchpad `shots/01~08`(휘발성).
- 사고: 화면 확인 중 `pkill -n` 패턴이 운영 NiceGUI(:8081, pid 1084)를 종료 → `launchctl kickstart gui/$UID/com.dongpirang.tunnel`로 즉시 복구(:8081·:8501 HTTP 200). 운영 앱은 아직 이전 코드로 떠 있을 수 있어, 새 기능을 쓰려면 Owner가 재기동한다.

## 남은 것 (Owner)

- ~~D-013의 Q1~Q7 기본값 확인~~ → 2026-11-28 Owner 확정("추천기는 기본값대로 확정하고 다시 띄워").
- 운영 앱 재기동(새 코드 반영): NiceGUI 프로세스를 내리고 `launchctl kickstart -k gui/$(id -u)/com.dongpirang.tunnel`.
- launchd `com.dongpirang.drafts`는 내리지 않는 것을 권장(리마인더·답글 씨앗·소재 변환이 계속 이 배치에 기댐). 팁만 다시 켜려면 queue.json `settings.tip_drafts_enabled: true`.
