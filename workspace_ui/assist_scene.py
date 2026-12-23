"""하루 한 장면 입력, 교정 결과 비교, 초안 선택."""

from __future__ import annotations

from base64 import b64encode
from pathlib import Path

from nicegui import app, run, ui

import content_queue
import daily_scene
from workspace_ui import job_view
from workspace_ui.copy import copy


QUEUE_PATH = content_queue.QUEUE_PATH


def render_section() -> None:
    from workspace_ui.app import init_user_settings

    store = app.storage.user
    settings = init_user_settings()
    store.setdefault("scene_input", "")
    store.setdefault("scene_photo_path", None)
    store.setdefault("scene_job_id", None)
    working = False

    async def upload(event) -> None:
        nonlocal working
        if working:
            event.sender.reset()
            return
        working = True
        try:
            if event.file.size() > daily_scene.MAX_PHOTO_BYTES:
                raise ValueError("photo_too_big")
            data = await event.file.read()
            store["scene_photo_path"] = await run.io_bound(
                daily_scene.save_photo, data, event.file.name, media_dir=daily_scene.MEDIA_DIR,
            )
        except ValueError as error:
            ui.notify(copy(f"scene_{error}"))
        except OSError:
            ui.notify(copy("scene_photo_save_error"))
        finally:
            working = False
            event.sender.reset()
        render.refresh()

    def remove_photo() -> None:
        if not working:
            store["scene_photo_path"] = None
            render.refresh()

    async def submit() -> None:
        nonlocal working
        if working or job_view.is_pending(job_view.load_job(store["scene_job_id"])):
            return
        text = store["scene_input"].strip()
        if not text:
            ui.notify(copy("scene_required"))
            return
        if len(text) > daily_scene.MAX_INPUT_CHARS:
            ui.notify(copy("scene_too_long"))
            return
        working = True
        try:
            job = await run.io_bound(
                daily_scene.submit_scene, text, photo_path=store["scene_photo_path"],
                engine=settings["engine"], language=settings["language"],
            )
            if job is not None:
                store["scene_job_id"] = job["id"]
        except TimeoutError:
            ui.notify(copy("queue_busy"))
        finally:
            working = False
        render.refresh()

    async def save(job: dict, text: str, choice: str) -> None:
        nonlocal working
        if working or store["scene_job_id"] != job["id"]:
            return
        working = True
        try:
            result = job["result"]
            draft = await run.io_bound(
                daily_scene.enqueue, text, original=result["original"], choice=choice,
                photo_path=result.get("photo_path"), job_id=job["id"], queue_path=QUEUE_PATH,
            )
            if draft is not None:
                store.update(scene_input="", scene_photo_path=None, scene_job_id=None)
                ui.notify(copy("scene_saved"))
        except TimeoutError:
            ui.notify(copy("queue_busy"))
        finally:
            working = False
        render.refresh()

    @ui.refreshable
    def render() -> None:
        job_id = store["scene_job_id"]
        job = job_view.load_job(job_id)
        with ui.column().classes("workspace-card w-full gap-2"):
            ui.label(copy("scene_title")).classes("text-base font-semibold")
            ui.label(copy("scene_hint")).classes("workspace-hint")
            ui.textarea(placeholder=copy("scene_placeholder")) \
                .props(f"autogrow outlined dense maxlength={daily_scene.MAX_INPUT_CHARS}") \
                .classes("w-full").bind_value(store, "scene_input").mark("scene-input")
            uploader = ui.upload(
                label=copy("scene_photo_label"), auto_upload=True,
                max_file_size=daily_scene.MAX_PHOTO_BYTES, on_upload=upload,
            ).props('accept="image/*"').classes("w-full").mark("scene-photo")
            uploader.on(
                "rejected",
                lambda event: ui.notify(copy(
                    "scene_photo_too_big" if event.args else "scene_photo_bad_type"
                )),
                js_handler="items => emit(items.some(item => item.failedProp === 'max-file-size'))",
            )
            if store["scene_photo_path"]:
                ui.button(copy("scene_remove_photo"), on_click=remove_photo) \
                    .props("flat dense").mark("scene-remove-photo")
            button = ui.button(copy("scene_submit"), on_click=submit) \
                .props("unelevated").classes("w-full").mark("scene-submit")
            button.set_enabled(not job_view.is_pending(job))

        if job_id:
            job_view.render_job(
                job, on_result=lambda completed: _render_result(completed, save),
                on_retry=submit, marker="scene-job",
            )
            job_view.watch_jobs({job_id: (job or {}).get("status")}, on_change=render.refresh)

    render()


def _render_result(job: dict, save) -> None:
    result = job["result"]
    if result.get("photo_path"):
        _render_photo(result["photo_path"])

    choice = "original"
    if result["fallback"]:
        guard = result["guard"]
        detail = ", ".join(
            item for key in ("new_numbers", "new_names", "new_words") for item in guard.get(key, [])
        ) or copy("scene_guard_detail")
        ui.label(copy("scene_fallback_notice", detail=detail)).classes("workspace-hint") \
            .mark("scene-fallback")
        choice = "fallback"
    elif not result["changed"]:
        ui.label(copy("scene_same_notice")).classes("workspace-hint").mark("scene-same")

    with ui.element("div").classes("w-full grid grid-cols-1 sm:grid-cols-2 gap-3"):
        _result_card("original", result["original"], choice, job, save)
        if result["changed"] and not result["fallback"]:
            _result_card("polished", result["polished"], "polished", job, save)


def _result_card(label: str, text: str, choice: str, job: dict, save) -> None:
    async def pick() -> None:
        await save(job, text, choice)

    with ui.column().classes("workspace-card w-full min-w-0").mark(f"scene-{label}"):
        ui.label(copy(f"scene_{label}_label")).classes("font-semibold")
        ui.label(text).classes("w-full whitespace-pre-wrap break-words")
        ui.button(copy("scene_pick"), on_click=pick).props("unelevated dense") \
            .classes("w-full").mark(f"scene-pick-{choice}")


def _render_photo(photo_path: str) -> None:
    path = Path(photo_path).resolve()
    extension = path.suffix.removeprefix(".")
    if path.parent != daily_scene.MEDIA_DIR.resolve() or extension not in daily_scene.PHOTO_TYPES:
        return

    async def load_preview() -> None:
        try:
            data = await run.io_bound(path.read_bytes)
        except OSError:
            return
        mime = "jpeg" if extension == "jpg" else extension
        preview.set_source(f"data:image/{mime};base64,{b64encode(data).decode('ascii')}")
        preview.set_visibility(True)

    preview = ui.image().classes("w-32 rounded").props("fit=contain").mark("scene-preview")
    preview.set_visibility(False)
    ui.timer(0, load_preview, once=True)
