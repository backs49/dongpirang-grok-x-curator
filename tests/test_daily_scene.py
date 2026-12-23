from pathlib import Path

import pytest

import daily_scene as scene
from content_queue import load_queue


def test_photo_saved_to_unique_relative_path(tmp_path):
    image = b"\x89PNG\r\n\x1a\nimage"
    first = Path(scene.save_photo(image, "../same.PNG", media_dir=tmp_path))
    second = Path(scene.save_photo(image, "same.PNG", media_dir=tmp_path))
    assert first != second
    assert not first.is_absolute()
    assert first.resolve().parent == tmp_path.resolve()
    assert first.read_bytes() == image


@pytest.mark.parametrize("name", ["image.jpeg", "image.JPG"])
def test_jpeg_photos_saved_as_jpg(name, tmp_path):
    image = b"\xff\xd8\xffimage"
    saved = Path(scene.save_photo(image, name, media_dir=tmp_path))
    assert saved.suffix == ".jpg"
    assert saved.read_bytes() == image


@pytest.mark.parametrize(("data", "name", "error"), [
    (b"\x89PNG", "photo.jpeg", "photo_bad_type"),
    (b"\xff\xd8\xff", "photo.png", "photo_bad_type"),
    (b"RIFFxxxxWAVE", "photo.webp", "photo_bad_type"),
    (b"x" * (scene.MAX_PHOTO_BYTES + 1), "photo.png", "photo_too_big"),
])
def test_invalid_photos(data, name, error, tmp_path):
    with pytest.raises(ValueError, match=error):
        scene.save_photo(data, name, media_dir=tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("photo", [None, "content_queue/media/scene-test.png"])
def test_enqueue_only_creates_draft(photo, tmp_path):
    queue = tmp_path / "queue.json"
    assert scene.enqueue(" ", original="원문", choice="original", queue_path=queue) is None
    draft = scene.enqueue("다듬은 글", original="원문", choice="polished",
                          photo_path=photo, job_id="job", queue_path=queue)
    assert load_queue(queue)["drafts"] == [draft]
    assert {key: draft[key] for key in (
        "status", "pillar", "origin", "source_kind", "owner_original", "assist_choice", "source_job_id"
    )} == dict(status="draft", pillar="retrospective", origin="workspace", source_kind="scene",
              owner_original="원문", assist_choice="polished", source_job_id="job")
    assert draft.get("media_paths") == ([photo] if photo else None)


def test_submit_run_and_demo():
    request = {"text": "노을을  봤다", "photo_path": "scene.png"}

    def submit(kind, payload, *, engine, language):
        assert (kind, payload, engine, language) == ("scene", request, "fake", "ko")
        return {"id": "job"}

    assert scene.submit_scene(" ", engine="fake", language="ko", submitter=submit) is None
    assert scene.submit_scene(**request, engine="fake", language="ko", submitter=submit) == {"id": "job"}

    class Grok:
        def polish_owner_text(self, text, *, purpose, language):
            assert (text, purpose, language) == (request["text"], "scene", "ja")
            return {"polished": "노을을 봤다"}

    assert scene.run_job(Grok(), request, language="ja") == {
        "polished": "노을을 봤다", "photo_path": "scene.png",
    }
    demo = scene.demo_result(request)
    assert demo["original"] == request["text"]
    assert demo["polished"] == "노을을 봤다"
    assert demo["changed"] and demo["guard"]["ok"] and not demo["fallback"]
    assert demo["photo_path"] == request["photo_path"]
