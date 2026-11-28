from nicegui.testing import user_simulation

import reply_promote
import workspace_job_runner
from workspace_ui import assist_replies, job_view
from workspace_ui.copy import _W

ORIGINAL = "배포하다가 커서가 꺼졌다 그냥 웃음만 나왔다"


async def test_reply_candidate_submit_and_save_fallback(monkeypatch):
    candidate = {**reply_promote.DEMO_CANDIDATES[0], "text": ORIGINAL}
    calls, saved = [], []
    monkeypatch.setattr(reply_promote, "list_candidates", lambda **_: [candidate] if not saved else [])
    job = {
        "id": "job", "status": "completed",
        "result": {
            "reply_id": candidate["reply_id"], "original": ORIGINAL, "parent_text": "",
            "post": ORIGINAL, "fallback": True,
            "guard": {"new_numbers": ["2"], "new_names": ["Cursor"]},
        },
    }

    def submit(kind, request, **settings):
        calls.append((kind, request, settings))
        return job

    def enqueue(text, **kwargs):
        saved.append((text, kwargs))
        return {"status": "draft"}

    monkeypatch.setattr(workspace_job_runner, "submit_job", submit)
    monkeypatch.setattr(job_view, "load_job", lambda job_id: job if job_id == job["id"] else None)
    monkeypatch.setattr(reply_promote, "enqueue", enqueue)
    async with user_simulation(assist_replies.render_section) as user:
        await user.open("/")
        await user.should_see(ORIGINAL)
        user.find(marker=f"reply-promote-pick-{candidate['reply_id']}").click()
        await user.should_see("AI가 답글에 없던 내용(2, Cursor)을 넣어서 답글 그대로 두었다.")
        await user.should_not_see("맥락을 보탠 글")
        assert len(calls) == 1
        kind, request, settings = calls[0]
        assert kind == "reply_promote"
        assert request == {"reply_id": candidate["reply_id"], "parent_id": None, "text": ORIGINAL}
        assert settings["language"] == "ko"
        user.find(marker="reply-promote-save-original").click()
        await user.should_see("최근 14일 안에 옮길 만한 답글이 없다.")
        assert saved == [(ORIGINAL, {
            "reply_id": candidate["reply_id"], "original": ORIGINAL, "parent_text": "",
            "choice": "fallback", "job_id": "job",
        })]
        await user.should_see("초안으로 넣었다. 발행은 승인해야 나간다.")


def test_reply_copy_in_three_languages():
    for suffix in ("title", "hint", "empty", "archive_at", "metrics", "make", "original_label",
                   "ai_label", "fallback_notice", "fallback_length", "fallback_words",
                   "skip_notice", "pick", "saved", "already"):
        assert set(_W[f"reply_promote_{suffix}"]) == {"ko", "en", "ja"}
