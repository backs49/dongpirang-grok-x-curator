from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

import content_queue
import reply_promote
import reply_seeds
import stance_archive
from grok_client import GrokClient
from tests.test_generate_drafts import _run, generate_drafts

NOW = datetime(2026, 11, 28, tzinfo=timezone.utc)
ORIGINAL = "배포하다가 커서가 꺼졌다 그냥 웃음만 나왔다"


def row(rid, text=ORIGINAL, *, day=27, parent="90", metrics=None):
    return {
        "id": rid,
        "text": text,
        "created_at": f"2026-11-{day:02d}T10:00:00Z",
        "referenced_tweets": [{"type": "replied_to", "id": parent}] if parent else [],
        "public_metrics": metrics,
    }


def test_rank_uses_shared_filters_and_reactions():
    generated = stance_archive._norm("배포 창을 닫으니 잠깐 조용해졌다")
    recent = [
        row("10"), row("11", metrics={"reply_count": 5}),
        row("12", parent=None), row("13", "짧다"),
        row("14", ORIGINAL + " 감사합니다"), row("15", ORIGINAL + " 찰떡이"),
        row("16", "배포 창을 닫으니 잠깐 조용해졌다"),
    ]
    assert [x["reply_id"] for x in reply_seeds.pick_seeds(
        recent, after_id=None, now=NOW, generated=generated
    )] == ["10", "11"]
    rows = recent + [row("9", day=20), row("8", day=10)]
    assert [x["reply_id"] for x in reply_seeds.rank_replies(
        rows, now=NOW, generated=generated
    )] == ["11", "10", "9"]
    assert [x["reply_id"] for x in reply_seeds.rank_replies(
        rows, now=NOW, days=2, exclude_ids={"11"}, limit=1, generated=generated
    )] == ["10"]
    assert reply_seeds.reaction_score(None) == reply_seeds.reaction_score({}) == 0
    assert reply_seeds.reaction_score({
        "reply_count": 1, "quote_count": 1, "retweet_count": 1,
        "like_count": 1, "bookmark_count": 1,
    }) == 12.5


@pytest.fixture(autouse=True)
def isolated_archive(monkeypatch, tmp_path):
    monkeypatch.setattr(stance_archive, "ARCHIVE_PATH", tmp_path / "my_posts.json")
    monkeypatch.setattr(stance_archive, "GENERATED_PATHS", ())
    monkeypatch.setattr("voice_card.build_voice_block", lambda: "")


@pytest.mark.parametrize(("prefix", "parent", "fallback"), [
    ("새벽 2시에 ", "", True),
    ("Cursor 얘기. ", "", True),
    ("Cursor 얘기. ", "Cursor 업데이트", False),
    ("20달러 얘기. ", "20달러 요금제", True),
    ("제주 여행 회의 보고 구매 취소 결제 환불 항의 마감 퇴근 이후 ", "", True),
    ("배포 얘기. ", "", False),
])
def test_draft_guard(prefix, parent, fallback):
    post = prefix + ORIGINAL
    grok = GrokClient(provider=SimpleNamespace(generate_json=lambda *_: {"post": post}))
    result = grok.draft_from_reply(ORIGINAL, parent)
    assert result["fallback"] is fallback
    assert result["guard"]["ok"] is not fallback
    assert result["post"] == (ORIGINAL if fallback else post)
    assert (result["pillar"], result["image_prompt"]) == ("curation", "")


@pytest.mark.parametrize("result", [{"skip": True, "reason": "맥락 필요"}, {"error": "failed"}])
def test_run_job_when_parent_fetch_fails(result):
    def fail(_):
        raise OSError("offline")

    def draft(text, parent):
        assert (text, parent) == (ORIGINAL, "")
        return result

    response = reply_promote.run_job(SimpleNamespace(draft_from_reply=draft),
                                     {"reply_id": "10", "text": ORIGINAL, "parent_id": "90"},
                                     language="ja", fetch_parent=fail)
    expected = result if "error" in result else {
        "reply_id": "10", "original": ORIGINAL, "parent_text": "", **result,
    }
    assert response == expected


def test_archive_candidates_and_demo():
    import json

    stance_archive.ARCHIVE_PATH.write_text(json.dumps([row("10"), row("11")]))
    before = stance_archive.ARCHIVE_PATH.read_bytes()
    queue = {"materials": [{"reply_id": "10"}]}
    assert [x["reply_id"] for x in reply_promote.list_candidates(now=NOW, queue_data=queue)] == ["11"]
    assert stance_archive.ARCHIVE_PATH.read_bytes() == before
    assert reply_promote.list_candidates(rows=[], queue_data=queue, demo=True) == reply_promote.DEMO_CANDIDATES
    result = reply_promote.demo_result({"reply_id": "10", "text": ORIGINAL})
    assert result["guard"]["ok"] and not result["fallback"] and ORIGINAL in result["post"]


def test_enqueue_and_batch_deduplicate(tmp_path, monkeypatch):
    monkeypatch.setattr(generate_drafts, "LOG_PATH", tmp_path / "draft_log.jsonl")
    path = tmp_path / "queue.json"
    kwargs = dict(reply_id="10", original=ORIGINAL, choice="original", queue_path=path)
    assert reply_promote.enqueue(" ", **kwargs) is None
    draft = reply_promote.enqueue(ORIGINAL, job_id="job", parent_text="원글", **kwargs)
    assert draft["status"] == "draft" and draft["slot"] is None
    assert draft["pillar"] == "curation" and draft["source_kind"] == "reply_promote"
    assert draft["owner_original"] == ORIGINAL and draft["assist_choice"] == "original"
    assert draft["source_job_id"] == "job"
    assert reply_promote.enqueue(ORIGINAL, **kwargs) is None
    queue = content_queue.load_queue(path)
    material, = queue["materials"]
    assert material["used"] and material["id"] == draft["material_id"]
    assert material["origin"] == "reply" and material["promoted_by"] == "owner"
    assert material["reply_id"] == "10" and material["parent_text"] == "원글"
    summary, saved, grok = _run(tmp_path, queue, seed_source=lambda *_: (
        [{"reply_id": "10", "text": ORIGINAL}], "10",
    ))
    assert summary["reply_seeds_added"] == 0 and grok.reply_calls == []
    assert sum(m.get("reply_id") == "10" for m in saved["materials"]) == 1
    assert all(d["status"] == "draft" for d in saved["drafts"])


def test_default_parent_fetch_and_guard(monkeypatch):
    fake_env = {}
    monkeypatch.setattr("publisher.load_env", lambda: fake_env)

    def fetch(env, ids):
        assert env is fake_env and ids == ["90"]
        return {"90": "Cursor 요금은 20달러"}

    monkeypatch.setattr("archive_refresh.fetch_texts", fetch)
    request = {"reply_id": "10", "text": ORIGINAL, "parent_id": "90"}
    grok = GrokClient(provider=SimpleNamespace(
        generate_json=lambda *_: {"post": f"Cursor 20달러 얘기. {ORIGINAL}"}
    ))
    result = reply_promote.run_job(grok, request, language="ko")
    assert result["parent_text"] == "Cursor 요금은 20달러"
    assert result["post"] == ORIGINAL and result["fallback"] is True
    assert result["guard"]["new_numbers"] == ["20"]
    assert result["guard"]["new_names"] == []


def test_batch_saves_guard_fallback_as_draft(tmp_path, monkeypatch):
    monkeypatch.setattr(generate_drafts, "LOG_PATH", tmp_path / "draft_log.jsonl")
    grok = GrokClient(provider=SimpleNamespace(
        generate_json=lambda *_: {"post": f"새벽 2시에 {ORIGINAL}"}
    ))
    queue = content_queue.empty_queue()
    # 팁 경로가 열리지 않도록 일반 재고만 채운다.
    for _ in range(generate_drafts.STOCK_TARGET):
        content_queue.add_draft(queue, text="대기 중인 일반 초안", pillar="curation")
    summary, saved, _ = _run(tmp_path, queue, grok=grok, seed_source=lambda *_: (
        [{"reply_id": "10", "text": ORIGINAL}], "10",
    ))
    assert summary["reply_seeds_added"] == 1
    draft = saved["drafts"][-1]
    assert (draft["text"], draft["status"], draft["slot"]) == (ORIGINAL, "draft", None)
