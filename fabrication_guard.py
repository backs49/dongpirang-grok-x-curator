"""날조 가드: AI가 손본 글에 주인의 입력에 없던 숫자·이름·말이 들어갔는지 본다.

2026-11 야간 tip 초안은 11건 중 10건이 반려됐고, 프롬프트 규칙을 보강한 뒤에도
지어낸 경험이 절반 가까이 남았다(docs/tasks/archive/2026-11-22-tip-fabrication.md).
그래서 주인의 글을 거드는 경로(답글 → 원글, 하루 한 장면)는 프롬프트에 더해
코드로 한 번 더 막는다. 막히면 AI 출력 대신 주인의 원문을 쓴다.

순수 함수만 둔다. 파일·네트워크·프로바이더를 건드리지 않는다.
설계: docs/tasks/2026-11-28-owner-assist-design.md 5절.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

GUARD_VERSION = 1

# 경로별 한도. 새 경로는 여기에 프로필을 더한다(호출자가 숫자를 흩어 놓지 않게).
PROFILES: dict[str, dict] = {
    # 하루 한 장면: 맞춤법·리듬만. 새 문장을 허용하지 않는다.
    "scene": {"max_new_words": 3, "max_added_chars": 30, "numbers_from_context": False},
    # 답글 → 원글: 원글 맥락 한 줄을 허용한다. 숫자는 주인의 답글에서만.
    "reply_promote": {"max_new_words": 8, "max_added_chars": 80, "numbers_from_context": False},
}

_DIGITS = re.compile(r"\d+(?:[.,]\d+)*")
# 긴 것을 앞에 둔다(열한 → 열).
_NATIVE = (
    r"(?:열한|열두|다섯|여섯|일곱|여덟|아홉|스무|서른|마흔|예순|일흔|여든|아흔"
    r"|한|두|세|네|열|쉰|[일이삼사오육칠팔구]?[십백천만]+)"
)
_COUNTER = r"(?:시간|차례|군데|가지|번|개|명|달|분|초|년|살|주|권|잔|장|곳|배|원|층|편|건|통|km|kg)"
# 단위 뒤는 끝·비한글·조사/접미 한 글자만 — "한 장면"의 '장'을 숫자로 잡지 않는다.
_KO_NUMBER = re.compile(
    rf"(?<![가-힣]){_NATIVE}\s?{_COUNTER}(?=$|[^가-힣]|[을를이가은는도에의째간씩만와과로])"
)
_DAY_WORDS = re.compile(r"(?<![가-힣])(?:하루|이틀|사흘|나흘|닷새|엿새|여드레|열흘|보름)")

_LATIN = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[.+#_\-'][A-Za-z0-9]+)*[+#]*")
_KATAKANA = re.compile(r"[ァ-ヺー]{2,}")

_HANGUL_WORD = re.compile(r"[가-힣]{2,}")
_JOSA = tuple(sorted(
    ("에게서", "으로는", "에서는", "이라도", "까지는", "으로", "에서", "에게", "까지",
     "부터", "처럼", "보다", "이랑", "하고", "이나", "은", "는", "이", "가", "을", "를",
     "의", "에", "도", "만", "랑", "와", "과", "로"),
    key=len, reverse=True,
))


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    new_numbers: tuple[str, ...] = ()
    new_names: tuple[str, ...] = ()
    new_words: tuple[str, ...] = ()
    too_long: bool = False
    empty: bool = False

    def as_dict(self) -> dict:
        return {
            "version": GUARD_VERSION,
            "ok": self.ok,
            "new_numbers": list(self.new_numbers),
            "new_names": list(self.new_names),
            "new_words": list(self.new_words),
            "too_long": self.too_long,
            "empty": self.empty,
        }


def _nfkc(text: str | None) -> str:
    return unicodedata.normalize("NFKC", text or "")


def extract_numbers(text: str) -> set[str]:
    """숫자 표현을 정규화해 모은다. '1,000'→'1000', '세 번'→'세번'."""
    text = _nfkc(text)
    found = {m.group().replace(",", "") for m in _DIGITS.finditer(text)}
    found |= {re.sub(r"\s", "", m.group()) for m in _KO_NUMBER.finditer(text)}
    found |= {m.group() for m in _DAY_WORDS.finditer(text)}
    return found


def extract_names(text: str) -> set[str]:
    """라틴 문자 단어와 가타카나 낱말(제품·서비스·사람 이름 후보)."""
    text = _nfkc(text)
    return {m.group() for m in _LATIN.finditer(text)} | {m.group() for m in _KATAKANA.finditer(text)}


def _name_key(name: str) -> str:
    key = re.sub(r"[^0-9a-z]", "", name.lower())
    return key or name


def _stem(word: str) -> str:
    for josa in _JOSA:
        if word.endswith(josa) and len(word) - len(josa) >= 2:
            return word[: -len(josa)]
    return word


def new_hangul_words(output: str, sources: Sequence[str]) -> list[str]:
    """앞 두 글자가 출처 어디에도 없는 한글 낱말(조사 뗀 꼴), 나온 순서대로 중복 없이."""
    pool = " ".join(re.sub(r"[^가-힣]+", " ", _nfkc(s)) for s in sources if s)
    seen: list[str] = []
    for m in _HANGUL_WORD.finditer(_nfkc(output)):
        stem = _stem(m.group())
        if stem in pool or stem[:2] in pool:
            continue
        if stem not in seen:
            seen.append(stem)
    return seen


def _core_len(text: str) -> int:
    return len(re.sub(r"\s", "", _nfkc(text)))


def check_fabrication(
    output: str,
    original: str,
    *,
    context: Sequence[str] = (),
    profile: str = "scene",
    max_new_words: int | None = None,
    max_added_chars: int | None = None,
    numbers_from_context: bool | None = None,
) -> GuardResult:
    """output 이 original(+context)에 없는 숫자·이름·말을 더했는지 본다.

    profile 은 PROFILES 의 키. 키워드 인자로 프로필 값을 덮을 수 있다(시험·실험용).
    모르는 profile 은 ValueError — 호출 코드의 오타이지 런타임 입력이 아니다.
    """
    if profile not in PROFILES:
        raise ValueError(f"unknown fabrication_guard profile: {profile!r}")
    limits = dict(PROFILES[profile])
    if max_new_words is not None:
        limits["max_new_words"] = max_new_words
    if max_added_chars is not None:
        limits["max_added_chars"] = max_added_chars
    if numbers_from_context is not None:
        limits["numbers_from_context"] = numbers_from_context

    if not (output or "").strip():
        return GuardResult(ok=False, empty=True)

    ctx = [c for c in context if c]
    number_pool = [original, *ctx] if limits["numbers_from_context"] else [original]
    allowed_numbers: set[str] = set()
    for source in number_pool:
        allowed_numbers |= extract_numbers(source)
    new_numbers = tuple(sorted(extract_numbers(output) - allowed_numbers))

    known_names = {_name_key(n) for s in [original, *ctx] for n in extract_names(s)}
    new_names = tuple(sorted({n for n in extract_names(output) if _name_key(n) not in known_names}))

    words = tuple(new_hangul_words(output, [original, *ctx]))
    too_long = _core_len(output) - _core_len(original) > limits["max_added_chars"]

    ok = (
        not new_numbers
        and not new_names
        and len(words) <= limits["max_new_words"]
        and not too_long
    )
    return GuardResult(ok, new_numbers, new_names, words, too_long)


def guard_or_fallback(output: str, original: str, **kwargs) -> tuple[str, GuardResult]:
    """가드를 통과하면 output(앞뒤 공백만 뗀 것), 아니면 original(앞뒤 공백만 뗀 것).

    돌려주는 글은 정규화하지 않는다 — NFKC 는 비교에만 쓴다('…' 같은 문자를 바꾸지 않게).
    kwargs 는 check_fabrication 의 키워드 인자 그대로.
    """
    result = check_fabrication(output, original, **kwargs)
    chosen = (output or "").strip() if result.ok else (original or "").strip()
    return chosen, result
