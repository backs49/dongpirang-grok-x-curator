"""테스트가 운영 앱(:8081)의 .nicegui 저장 폴더를 건드리지 않는지 지킨다."""

from pathlib import Path

from nicegui.storage import Storage

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_nicegui_storage_lives_outside_the_repo():
    # user_simulation 은 시작·종료 때 Storage.path 를 통째로 비운다.
    assert not Storage.path.is_relative_to(REPO_ROOT)


def test_storage_folder_keeps_the_name_pytest_ini_filters_on():
    # pytest.ini 의 ResourceWarning 예외 규칙이 ".nicegui/storage-*" 경로에만 걸린다.
    assert Storage.path.name == ".nicegui"
