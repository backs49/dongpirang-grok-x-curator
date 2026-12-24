"""pytest 공용 설정.

NiceGUI 의 user_simulation 은 시작·종료 때 저장 폴더를 통째로 비운다. 기본값은
현재 폴더의 .nicegui 라서, 저장소 루트에서 테스트를 돌리면 같은 폴더를 쓰는
운영 앱(:8081)의 세션 파일이 지워진다. 그래서 pytest 프로세스마다 임시 폴더를 쓴다.

NiceGUI 는 import 시점에 이 환경변수를 읽으므로 반드시 테스트 모듈보다 먼저,
즉 conftest 최상단에서 정해야 한다. 폴더 이름을 .nicegui 로 두는 것은 pytest.ini 의
경고 예외 규칙이 그 이름에 걸려 있어서다.
"""

import atexit
import os
import shutil
import tempfile

_storage_root = tempfile.mkdtemp(prefix="dongpirang-test-")
atexit.register(shutil.rmtree, _storage_root, ignore_errors=True)
os.environ["NICEGUI_STORAGE_PATH"] = os.path.join(_storage_root, ".nicegui")
