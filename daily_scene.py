"""하루 한 장면 작업과 초안 저장."""

from __future__ import annotations

from os.path import relpath
from pathlib import Path
from uuid import uuid4

import content_queue
import fabrication_guard
import workspace_job_runner


SOURCE_KIND = "scene"
PILLAR = "retrospective"
MAX_INPUT_CHARS = 280
MEDIA_DIR = Path("content_queue/media")
MAX_PHOTO_BYTES = 5 * 1024 * 1024
PHOTO_TYPES = {"jpg": b"\xff\xd8\xff", "png": b"\x89PNG", "gif": b"GIF8", "webp": b"RIFF"}


def submit_scene(
    text: str, *, photo_path: str | None = None, engine: str, language: str, submitter=None,
) -> dict | None:
    """빈 원문은 보내지 않는다. 글자 수 제한은 입력 화면에서 적용한다."""
    original = (text or "").strip()
    if not original:
        return None
    submit = submitter or workspace_job_runner.submit_job
    return submit(SOURCE_KIND, {"text": original, "photo_path": photo_path},
                  engine=engine, language=language)


def run_job(grok, request: dict, *, language: str) -> dict:
    result = grok.polish_owner_text(request["text"], purpose=SOURCE_KIND, language=language)
    if "error" in result:
        return result
    return {**result, "photo_path": request.get("photo_path")}


def demo_result(request: dict) -> dict:
    original = (request.get("text") or "").strip()
    if not original:
        return {"error": "text_required"}
    candidate = " ".join(original.split())
    polished, guard = fabrication_guard.guard_or_fallback(candidate, original, profile=SOURCE_KIND)
    return {
        "original": original,
        "polished": polished,
        "changed": polished != original,
        "fallback": not guard.ok,
        "guard": guard.as_dict(),
        "photo_path": request.get("photo_path"),
    }


def save_photo(data: bytes, filename: str, *, media_dir: Path = MEDIA_DIR) -> str:
    """검증된 사진을 고유 이름으로 저장하고 작업 디렉터리 기준 상대경로를 반환한다."""
    if len(data) > MAX_PHOTO_BYTES:
        raise ValueError("photo_too_big")
    extension = Path(filename).suffix.lower().removeprefix(".")
    if extension == "jpeg":
        extension = "jpg"
    signature = PHOTO_TYPES.get(extension)
    if signature is None or not data.startswith(signature):
        raise ValueError("photo_bad_type")
    if extension == "webp" and data[8:12] != b"WEBP":
        raise ValueError("photo_bad_type")

    media_dir.mkdir(parents=True, exist_ok=True)
    while True:
        path = media_dir / f"scene-{uuid4().hex[:12]}.{extension}"
        try:
            file = path.open("xb")
        except FileExistsError:
            continue
        with file:
            file.write(data)
        return Path(relpath(path)).as_posix()


def enqueue(
    text: str, *, original: str, choice: str, photo_path: str | None = None,
    job_id: str | None = None, queue_path: Path = content_queue.QUEUE_PATH,
) -> dict | None:
    if not (text or "").strip():
        return None
    with content_queue.queue_transaction(queue_path) as data:
        draft = content_queue.upsert_workspace_draft(
            data, None, text, PILLAR, source_job_id=job_id, source_kind=SOURCE_KIND,
        )
        draft.update(owner_original=original, assist_choice=choice)
        if photo_path:
            draft["media_paths"] = [photo_path]
        return draft
