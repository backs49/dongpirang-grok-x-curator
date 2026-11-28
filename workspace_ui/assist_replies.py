"""주인의 답글을 골라 초안으로 저장하는 섹션."""

from datetime import datetime

from nicegui import app, run, ui

import reply_promote
import stance_archive
import workspace_job_runner
from reply_seeds import PROMOTE_WINDOW_DAYS
from workspace_ui import job_view
from workspace_ui.copy import copy

_JOB_KEY = "reply_promote_job_id"


def render_section() -> None:
    from workspace_ui.app import init_user_settings

    store = app.storage.user
    settings = init_user_settings()
    submitting = False

    async def submit(candidate: dict) -> None:
        nonlocal submitting
        if submitting or job_view.is_pending(job_view.load_job(store.get(_JOB_KEY))):
            return
        submitting = True
        try:
            request = {key: candidate[key] for key in ("reply_id", "text", "parent_id")}
            job = await run.io_bound(
                workspace_job_runner.submit_job, "reply_promote", request,
                engine=settings["engine"], language=settings["language"],
            )
            store[_JOB_KEY] = job["id"]
            body.refresh()
        except TimeoutError:
            ui.notify(copy("queue_busy"))
        finally:
            submitting = False

    @ui.refreshable
    def body() -> None:
        job_id = store.get(_JOB_KEY)
        job = job_view.load_job(job_id)
        if job_id:
            job_view.render_job(
                job, on_result=lambda completed: _render_result(completed, store, body.refresh),
                marker="reply-promote-job",
            )
            job_view.watch_jobs({job_id: (job or {}).get("status")}, on_change=body.refresh)

        candidates = reply_promote.list_candidates(demo=settings["engine"] == "Demo")
        try:
            stamp = stance_archive.ARCHIVE_PATH.stat().st_mtime
        except OSError:
            pass
        else:
            at = datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M")
            ui.label(copy("reply_promote_archive_at", at=at)).classes("workspace-hint")
        if not candidates:
            ui.label(copy("reply_promote_empty", days=PROMOTE_WINDOW_DAYS)).classes("workspace-hint")

        for candidate in candidates:
            with ui.card().classes("w-full"):
                ui.label(candidate["text"]).classes("line-clamp-3 whitespace-pre-wrap")
                ui.label(candidate["created_at"][:10]).classes("workspace-hint")
                metrics = candidate["metrics"]
                ui.label(copy(
                    "reply_promote_metrics", impressions=metrics.get("impression_count") or 0,
                    likes=metrics.get("like_count") or 0, replies=metrics.get("reply_count") or 0,
                )).classes("workspace-hint")
                button = ui.button(
                    copy("reply_promote_make"), on_click=lambda _, item=candidate: submit(item),
                ).mark(f"reply-promote-pick-{candidate['reply_id']}")
                if job_view.is_pending(job):
                    button.disable()

    with ui.column().classes("w-full gap-3"):
        ui.label(copy("reply_promote_title")).classes("text-lg font-semibold")
        ui.label(copy("reply_promote_hint")).classes("workspace-hint")
        body()


def _render_result(job: dict, store, repaint) -> None:
    result = job["result"]
    original = result["original"]
    fallback = result.get("fallback")
    skip = result.get("skip")

    async def save(text: str, choice: str) -> None:
        try:
            draft = await run.io_bound(
                reply_promote.enqueue, text, reply_id=result["reply_id"], original=original,
                parent_text=result["parent_text"], choice=choice, job_id=job["id"],
            )
        except TimeoutError:
            ui.notify(copy("queue_busy"))
            return
        ui.notify(copy("reply_promote_saved" if draft else "reply_promote_already"))
        if store.get(_JOB_KEY) == job["id"]:
            store.pop(_JOB_KEY, None)
        repaint()

    if fallback:
        guard = result["guard"]
        detail = ", ".join(guard["new_numbers"] + guard["new_names"])
        if not detail:
            detail = copy("reply_promote_fallback_length" if guard.get("too_long") else
                          "reply_promote_fallback_words")
        ui.label(copy("reply_promote_fallback_notice", detail=detail)).classes("workspace-notice")
    if skip:
        ui.label(copy("reply_promote_skip_notice", reason=result["reason"])).classes("workspace-notice")

    with ui.element("div").classes("grid grid-cols-1 sm:grid-cols-2 gap-3 w-full"):
        with ui.card().classes("w-full min-w-0"):
            ui.label(copy("reply_promote_original_label")).classes("font-semibold")
            ui.label(original).classes("whitespace-pre-wrap break-words w-full")
            ui.button(
                copy("reply_promote_pick"),
                on_click=lambda: save(original, "fallback" if fallback else "original"),
            ).mark("reply-promote-save-original")
        if not fallback and not skip:
            with ui.card().classes("w-full min-w-0"):
                ui.label(copy("reply_promote_ai_label")).classes("font-semibold")
                ui.label(result["post"]).classes("whitespace-pre-wrap break-words w-full")
                ui.button(
                    copy("reply_promote_pick"), on_click=lambda: save(result["post"], "ai"),
                ).mark("reply-promote-save-ai")
