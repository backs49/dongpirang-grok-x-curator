"""주인의 답글을 골라 원글 초안으로 옮기는 작업."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import content_queue
import fabrication_guard
import reply_seeds

SOURCE_KIND = "reply_promote"
PILLAR = "curation"

DEMO_CANDIDATES = [
    {
        "reply_id": "demo-1",
        "parent_id": None,
        "text": "배포가 빨라진 것보다 어디서 멈췄는지 바로 보이는 게 더 좋더라고요.",
        "created_at": "2026-11-27T10:00:00+00:00",
        "metrics": {"impression_count": 240, "like_count": 8, "reply_count": 2},
        "score": 60.0,
    },
    {
        "reply_id": "demo-2",
        "parent_id": None,
        "text": "기능을 더 넣기 전에 손이 자꾸 가는 버튼부터 살펴봤어요.",
        "created_at": "2026-11-26T10:00:00+00:00",
        "metrics": {"impression_count": 150, "like_count": 4, "reply_count": 1},
        "score": 52.0,
    },
]


def list_candidates(
    *,
    now: datetime | None = None,
    rows: list[dict] | None = None,
    queue_data: dict | None = None,
    demo: bool = False,
) -> list[dict]:
    if queue_data is None:
        queue_data = content_queue.load_queue()
    exclude_ids = {str(m["reply_id"]) for m in queue_data.get("materials", []) if m.get("reply_id")}
    candidates = reply_seeds.rank_replies(
        reply_seeds.load_rows() if rows is None else rows,
        now=now or datetime.now(timezone.utc),
        exclude_ids=exclude_ids,
    )
    if not candidates and demo:
        return [candidate for candidate in DEMO_CANDIDATES if candidate["reply_id"] not in exclude_ids]
    return candidates


def _fetch_parent(parent_id: str) -> str:
    import archive_refresh
    import publisher

    return archive_refresh.fetch_texts(publisher.load_env(), [parent_id]).get(parent_id, "")


def run_job(grok, request: dict, *, language: str, fetch_parent=None) -> dict:
    """부모 글은 최선 노력으로 가져온다. 답글 생성 언어는 기존 경로에서 정한다."""
    original = (request.get("text") or "").strip()
    if not original:
        return {"error": "reply_required"}
    parent_text = ""
    if parent_id := request.get("parent_id"):
        try:
            parent_text = (fetch_parent or _fetch_parent)(parent_id) or ""
        except Exception:
            parent_text = ""
    result = grok.draft_from_reply(original, parent_text)
    if "error" in result:
        return result
    response = {"reply_id": request["reply_id"], "original": original, "parent_text": parent_text}
    if result.get("skip"):
        return {**response, "skip": True, "reason": result["reason"]}
    return {**response, "post": result["post"], "fallback": result["fallback"], "guard": result["guard"]}


def demo_result(request: dict) -> dict:
    original = (request.get("text") or "").strip()
    if not original:
        return {"error": "reply_required"}
    post, guard = fabrication_guard.guard_or_fallback(
        f"답글에 남긴 생각.\n\n{original}", original, profile="reply_promote"
    )
    return {
        "reply_id": request["reply_id"],
        "original": original,
        "parent_text": "",
        "post": post,
        "fallback": not guard.ok,
        "guard": guard.as_dict(),
    }


def enqueue(
    text: str,
    *,
    reply_id: str,
    original: str,
    parent_text: str = "",
    choice: str,
    job_id: str | None = None,
    queue_path: Path = content_queue.QUEUE_PATH,
) -> dict | None:
    text = (text or "").strip()
    original = (original or "").strip()
    if not text or not original:
        return None
    with content_queue.queue_transaction(queue_path) as data:
        if any(str(material.get("reply_id")) == reply_id for material in data["materials"]):
            return None
        material = content_queue.add_material(data, original, extra={
            "origin": "reply", "reply_id": reply_id, "parent_text": parent_text, "promoted_by": "owner",
        })
        draft = content_queue.add_draft(data, text=text, pillar=PILLAR, material_id=material["id"])
        draft.update(
            source_kind=SOURCE_KIND, source_job_id=job_id,
            owner_original=original, assist_choice=choice,
        )
    return draft
