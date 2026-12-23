import pytest
from nicegui import app, ui
from nicegui.testing import user_simulation

import daily_scene
from content_queue import load_queue
from workspace_ui import assist_scene, publish
from workspace_ui.app import build_workspace
from workspace_ui.copy import copy


@pytest.mark.parametrize("fallback", [False, True])
async def test_scene_submit_compare_and_save(monkeypatch, tmp_path, fallback):
    request_calls = []
    queue = tmp_path / "queue.json"
    monkeypatch.setattr(assist_scene, "QUEUE_PATH", queue)

    def submit(kind, request, *, engine, language):
        request_calls.append((kind, request))
        return {"id": "scene-job"}

    monkeypatch.setattr(daily_scene.workspace_job_runner, "submit_job", submit)
    original = "퇴근길에 노을을 봣다"
    polished = original if fallback else "퇴근길에 노을을 봤다"
    result = dict(original=original, polished=polished, changed=not fallback,
                  fallback=fallback, guard={"new_numbers": ["2"]} if fallback else {})
    job = dict(id="scene-job", status="completed", result=result)
    monkeypatch.setattr(assist_scene.job_view, "load_job", lambda job_id: job if job_id else None)

    @ui.page("/")
    def page():
        assist_scene.render_section()

    async with user_simulation(page) as user:
        await user.open("/")
        user.find(marker="scene-input").type(original)
        user.find(marker="scene-submit").click()
        await user.should_see(marker="scene-original")
        if fallback:
            await user.should_see(marker="scene-fallback")
            await user.should_not_see(marker="scene-polished")
            user.find(marker="scene-pick-fallback").click()
        else:
            await user.should_see(marker="scene-polished")
            user.find(marker="scene-pick-polished").click()
        await user.should_see(copy("scene_saved", "ko"))
        await user.should_not_see(marker="scene-original")
        assert user.find(marker="scene-input").elements.pop().value == ""

    assert request_calls == [("scene", {"text": original, "photo_path": None})]
    [draft] = load_queue(queue)["drafts"]
    assert draft["text"] == polished
    assert draft["status"] == "draft"
    assert draft["assist_choice"] == ("fallback" if fallback else "polished")


async def test_scene_draft_appears_when_returning_to_publish(monkeypatch, tmp_path):
    queue = tmp_path / "queue.json"
    monkeypatch.setattr(assist_scene, "QUEUE_PATH", queue)
    monkeypatch.setattr(publish, "QUEUE_PATH", queue)
    original = "퇴근길에 노을을 봤다"
    job = {
        "id": "scene-job",
        "status": "completed",
        "result": {
            "original": original, "polished": original, "changed": False,
            "fallback": True, "guard": {"new_numbers": ["2"]},
        },
    }
    monkeypatch.setattr(daily_scene.workspace_job_runner, "submit_job", lambda *args, **kwargs: job)
    monkeypatch.setattr(assist_scene.job_view, "load_job", lambda job_id: job if job_id == job["id"] else None)

    async with user_simulation(build_workspace) as user:
        await user.open("/")
        user.find(marker="nav-publish").click()
        await user.should_see(marker="publish-empty")

        user.find(marker="nav-assist").click()
        user.find(marker="scene-input").type(original)
        user.find(marker="scene-submit").click()
        await user.should_see(marker="scene-pick-fallback")
        user.find(marker="scene-pick-fallback").click()
        await user.should_see(copy("scene_saved", "ko"))
        [draft] = load_queue(queue)["drafts"]
        assert draft["status"] == "draft"

        user.find(marker="nav-publish").click()
        await user.should_see(marker=f"publish-card-{draft['id']}")
        await user.should_not_see(marker="publish-empty")


@pytest.mark.parametrize("status", ["draft", "error"])
async def test_media_card_offers_manual_publishing_without_scheduling(monkeypatch, tmp_path, status):
    queue = tmp_path / "queue.json"
    monkeypatch.setattr(publish, "QUEUE_PATH", queue)
    draft = daily_scene.enqueue(
        "사진 글", original="사진 글", choice="original",
        photo_path="content_queue/media/scene-example.png", queue_path=queue,
    )
    if status == "error":
        with publish.content_queue.queue_transaction(queue) as data:
            data["drafts"][0].update(status="error", error_reason="media_manual")

    @ui.page("/")
    def page():
        app.storage.user["publish_filter"] = "draft" if status == "draft" else "failed"
        publish.render_publish()

    async with user_simulation(page) as user:
        await user.open("/")
        await user.should_see(copy("scene_media_manual", "ko"))
        await user.should_not_see(marker=f"publish-schedule-{draft['id']}")
        await user.should_not_see(marker=f"publish-retry-{draft['id']}")
        await user.should_see(marker=f"publish-manual-x-{draft['id']}")
        assert publish.schedule_draft(draft["id"], queue_path=queue) is None
        user.find(marker=f"publish-manual-mark-{draft['id']}").click()
        await user.should_see(copy("editor_published", "ko"))
    [row] = load_queue(queue)["drafts"]
    assert row["status"] == "published" and row["manual_published"]
    assert not row.get("tweet_id")


@pytest.mark.parametrize("language", ["ko", "en", "ja"])
def test_scene_copy_is_localized(language):
    for name in (
        "title hint placeholder required too_long photo_label photo_too_big photo_bad_type "
        "submit original_label polished_label same_notice fallback_notice pick saved media_manual"
    ).split():
        key = f"scene_{name}"
        assert copy(key, language, detail="2") != key


async def test_optional_photo_is_uploaded_previewed_and_saved(monkeypatch, tmp_path):
    from nicegui.elements.upload_files import SmallFileUpload

    media = tmp_path / "media"
    queue = tmp_path / "queue.json"
    monkeypatch.setattr(daily_scene, "MEDIA_DIR", media)
    monkeypatch.setattr(assist_scene, "QUEUE_PATH", queue)
    jobs = {}

    def submit(kind, request, *, engine, language):
        job = dict(id="photo-job", status="completed", result=daily_scene.demo_result(request))
        jobs[job["id"]] = job
        return job

    monkeypatch.setattr(daily_scene.workspace_job_runner, "submit_job", submit)
    monkeypatch.setattr(assist_scene.job_view, "load_job", jobs.get)

    @ui.page("/")
    def page():
        assist_scene.render_section()

    async with user_simulation(page) as user:
        await user.open("/")
        uploader = next(iter(user.find(marker="scene-photo").elements))
        await uploader.handle_uploads([
            SmallFileUpload("photo.png", "image/png", b"\x89PNG\r\n\x1a\nimage"),
        ])
        await user.should_see(marker="scene-remove-photo")
        user.find(marker="scene-input").type("퇴근길 노을")
        user.find(marker="scene-submit").click()
        await user.should_see(marker="scene-same")
        await user.should_see(marker="scene-preview")
        user.find(marker="scene-pick-original").click()
        await user.should_see(copy("scene_saved", "ko"))
        await user.should_not_see(marker="scene-remove-photo")

    [draft] = load_queue(queue)["drafts"]
    [attachment] = draft["media_paths"]
    assert draft["assist_choice"] == "original"
    assert attachment == jobs["photo-job"]["result"]["photo_path"]
    assert len(list(media.iterdir())) == 1
