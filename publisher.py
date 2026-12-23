"""X API 발행 클라이언트 (OAuth 1.0a 사용자 컨텍스트).

.env 의 소비자 키 + 액세스 토큰으로 POST /2/tweets 를 호출한다.
키는 로그·예외 메시지에 절대 노출하지 않는다.
"""

from __future__ import annotations

import os
from pathlib import Path

import requests
from requests_oauthlib import OAuth1
from urllib3.exceptions import NewConnectionError

from providers.base import ProviderError

ENV_PATH = Path(".env")
POST_TWEET_URL = "https://api.x.com/2/tweets"

_REQUIRED_KEYS = (
    "X_API_KEY",
    "X_API_KEY_SECRET",
    "X_ACCESS_TOKEN",
    "X_ACCESS_TOKEN_SECRET",
)


class PostNotSentError(ProviderError):
    """글이 X에 올라가지 않은 것이 확실한 실패 — 다시 보내도 안전하다.

    post_text 가 던지는 그 밖의 예외는 전부 "올라갔는지 모름"이다. X API 에는
    중복 발행을 막는 멱등 키가 없으므로 그런 글은 자동으로 다시 보내면 안 된다.
    """


def _never_connected(exc: Exception) -> bool:
    """X 에 연결조차 못 한 실패인가 (DNS 실패, 연결 거부, 연결 시간 초과)."""
    if isinstance(exc, requests.exceptions.ConnectTimeout):
        return True
    # requests 는 DNS 실패·연결 거부와 전송 중 끊김을 모두 ConnectionError 로
    # 던진다. 원인이 NewConnectionError 일 때만 요청이 나가지 않은 것이 확실하다.
    cause = exc.args[0] if exc.args else None
    return isinstance(getattr(cause, "reason", None), NewConnectionError)


def load_env(path: Path = ENV_PATH) -> dict:
    """단순 .env 파서. 환경변수가 이미 있으면 그것을 우선한다."""
    values: dict[str, str] = {}
    path = Path(path)
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    for key in _REQUIRED_KEYS:
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


class XPublisher:
    def __init__(self, env: dict | None = None):
        self._env = env if env is not None else load_env()

    def is_configured(self) -> bool:
        return all(self._env.get(k) for k in _REQUIRED_KEYS)

    def _auth(self) -> OAuth1:
        return OAuth1(
            self._env["X_API_KEY"],
            self._env["X_API_KEY_SECRET"],
            self._env["X_ACCESS_TOKEN"],
            self._env["X_ACCESS_TOKEN_SECRET"],
        )

    def post_text(self, text: str) -> dict:
        """텍스트 포스트를 발행하고 {"id": ..., "text": ...} 를 돌려준다.

        올라가지 않은 것이 확실하면 PostNotSentError 를, 결과를 알 수 없으면
        다른 예외를 던진다.
        """
        if not self.is_configured():
            raise PostNotSentError("X API keys are not configured (.env)")

        text = (text or "").strip()
        if not text:
            raise PostNotSentError("empty post text")

        try:
            response = requests.post(
                POST_TWEET_URL,
                json={"text": text},
                auth=self._auth(),
                timeout=30,
            )
        except Exception as exc:
            error_type = PostNotSentError if _never_connected(exc) else ProviderError
            raise error_type(f"X API request failed: {type(exc).__name__}")

        if response.status_code >= 400:
            detail = ""
            try:
                body = response.json()
                detail = body.get("detail") or body.get("title") or str(body)[:200]
            except Exception:
                detail = (response.text or "")[:200]
            # 4xx 는 X 가 요청을 거절한 것이다. 5xx 와 408 은 처리 도중 응답만
            # 실패했을 수 있어 올라갔는지 알 수 없다.
            rejected = response.status_code < 500 and response.status_code != 408
            error_type = PostNotSentError if rejected else ProviderError
            raise error_type(f"X API error HTTP {response.status_code}: {detail}")

        data = response.json().get("data", {})
        if not data.get("id"):
            raise ProviderError("X API returned no tweet id")
        return data
