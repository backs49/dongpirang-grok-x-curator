"""'내 글' 영역에 하루 한 장면과 답글 → 원글 섹션을 표시한다."""

import importlib

from nicegui import ui

from workspace_ui.copy import copy

# 위에서부터 그리는 순서. 각 모듈은 render_section()을 제공한다.
ASSIST_SECTIONS = ("workspace_ui.assist_scene", "workspace_ui.assist_replies")


def _load_section(name: str):
    """섹션 모듈 자체가 아직 없으면 건너뛴다."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name != name:
            raise
        return None


def render_assist() -> None:
    ui.label(copy("nav_assist")).classes("workspace-area-title")
    ui.label(copy("assist_hint")).classes("workspace-hint")
    shown = 0
    for name in ASSIST_SECTIONS:
        module = _load_section(name)
        if module is not None:
            module.render_section()
            shown += 1
    if not shown:
        ui.label(copy("assist_empty")).classes("workspace-hint")
