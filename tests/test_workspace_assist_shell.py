import sys

import pytest
from nicegui import app
from nicegui.testing import user_simulation

from workspace_ui import assist
from workspace_ui.app import build_workspace


async def test_assist_shows_placeholder_on_default_landing(monkeypatch):
    monkeypatch.setattr(assist, "_load_section", lambda name: None)
    async with user_simulation(build_workspace) as user:
        await user.open("/")
        await user.should_see("아직 준비 중이다.")
        with user.client:
            tabs = next(iter(user.find(marker="workspace-navigation").elements))
        assert tabs.value == "assist"


async def test_workspace_respects_saved_area():
    def page():
        app.storage.user["last_area"] = "polish"
        build_workspace()

    async with user_simulation(page) as user:
        await user.open("/")
        with user.client:
            tabs = next(iter(user.find(marker="workspace-navigation").elements))
        assert tabs.value == "polish"


def test_load_section_skips_missing_module_but_raises_missing_dependency(monkeypatch):
    name = "workspace_ui.assist_scene"
    monkeypatch.setitem(sys.modules, name, None)
    assert assist._load_section(name) is None

    def import_broken_section(name):
        raise ModuleNotFoundError(name="missing_dependency")

    monkeypatch.setattr(assist.importlib, "import_module", import_broken_section)
    with pytest.raises(ModuleNotFoundError) as exc:
        assist._load_section(name)
    assert exc.value.name == "missing_dependency"
