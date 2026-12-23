"""Neon·Claude 팁 초안 블라인드 비교 도구. 엔진은 전부 가짜라 실제 CLI 호출은 없다."""

from __future__ import annotations

import importlib.util
import json
import random
import sys
from pathlib import Path

import pytest

import ideas_history
from content_queue import empty_queue, save_queue
from providers.agy_cli import LOGIN_HINT

_spec = importlib.util.spec_from_file_location(
    "blind_tip_eval", Path(__file__).parent.parent / "scripts" / "blind_tip_eval.py"
)
bte = importlib.util.module_from_spec(_spec)
sys.modules["blind_tip_eval"] = bte
_spec.loader.exec_module(bte)

NEON, CLAUDE = bte.ENGINES


class _FakeEngine:
    def __init__(self, tag, results=None, count=5):
        self.tag, self.results, self.count, self.calls = tag, list(results or []), count, []

    def generate_ideas(self, keywords, length=0):
        self.calls.append(keywords)
        if self.results:
            result = self.results.pop(0)
            if isinstance(result, Exception):
                raise result
            if result is not None:
                return result
        n = len(self.calls)
        return {"ideas": [
            {"title": f"제목-{self.tag}", "content": f"{self.tag}{n}-{i}"} for i in range(self.count)
        ]}


def _engines(**kw):
    return {NEON: kw.get("neon") or _FakeEngine("ㄴ"), CLAUDE: kw.get("claude") or _FakeEngine("ㅋ")}


def _generate(tmp_path, engines=None, keywords=("키워드",), rounds=1, seed=1):
    session = tmp_path / "s"
    bte.generate(engines or _engines(), list(keywords), rounds, session,
                 rng=random.Random(seed), say=lambda *_: None)
    return session


def _vote(session, answers):
    answers = iter(answers)
    shown = []
    done = bte.vote(session, ask=lambda _="": next(answers), say=lambda *a: shown.append(" ".join(map(str, a))))
    return done, "\n".join(shown)


def _side(session, pair_id, engine):
    key = bte.load_key(session)["pairs"][pair_id]
    return "a" if key["a"] == engine else "b"


def test_pairs_use_the_same_keywords_for_both_engines(tmp_path):
    engines = _engines()
    session = _generate(tmp_path, engines, keywords=("가", "나"), rounds=2)
    assert engines[NEON].calls == engines[CLAUDE].calls == ["가", "나", "가", "나"]
    pairs = bte.load_pairs(session)
    assert len(pairs) == 20
    for pair in pairs:  # 한 쌍에는 같은 호출 회차의 두 엔진 글이 하나씩 들어간다
        a, b = pair["a"], pair["b"]
        assert {a[0], b[0]} == {"ㄴ", "ㅋ"} and a[1:] == b[1:]


def test_blind_file_and_voting_screen_never_name_the_engine(tmp_path):
    session = _generate(tmp_path)
    blind = (session / "pairs.json").read_text(encoding="utf-8")
    _, shown = _vote(session, ["a", "0"] * 5)
    for text in (blind, shown):
        for leak in (NEON, CLAUDE, "agy", "Neon", "Claude", "제목-"):
            assert leak not in text


def test_sides_are_mixed_and_key_matches_the_text(tmp_path):
    session = _generate(tmp_path, rounds=6)
    sides = []
    for pair in bte.load_pairs(session):
        side = _side(session, pair["id"], NEON)
        assert pair[side].startswith("ㄴ")
        sides.append(side)
    assert set(sides) == {"a", "b"}


def test_failed_round_is_recorded_not_filled_in(tmp_path):
    claude = _FakeEngine("ㅋ", results=[{"error": "시간 초과"}, RuntimeError("깨진 응답")])
    session = _generate(tmp_path, _engines(claude=claude), rounds=3)
    assert len(bte.load_pairs(session)) == 5
    calls = [c for c in bte.load_key(session)["calls"] if c["engine"] == CLAUDE]
    assert [c["error"] for c in calls] == ["시간 초과", "깨진 응답", ""]


def test_agy_logout_stops_the_run_but_keeps_finished_rounds(tmp_path):
    neon = _FakeEngine("ㄴ", results=[None, {"error": f"agy CLI error: {LOGIN_HINT}"}])
    session = _generate(tmp_path, _engines(neon=neon), rounds=4)
    assert len(neon.calls) == 2
    assert len(bte.load_pairs(session)) == 5


def test_uneven_draft_counts_are_cut_to_the_shorter_side(tmp_path):
    session = _generate(tmp_path, _engines(neon=_FakeEngine("ㄴ", count=3)))
    assert len(bte.load_pairs(session)) == 3


def test_voting_can_stop_and_resume(tmp_path):
    session = _generate(tmp_path)
    done, _ = _vote(session, ["a", "0", "b", "q"])  # 두 번째 쌍은 반만 답해서 저장되지 않는다
    assert not done and len(bte.load_votes(session)) == 1
    done, _ = _vote(session, ["=", "?"] * 4)
    assert done and len(bte.load_votes(session)) == 5


def test_end_of_input_stops_voting_cleanly(tmp_path):
    session = _generate(tmp_path)

    def closed(_=""):
        raise EOFError

    assert bte.vote(session, ask=closed, say=lambda *_: None) is False


def test_unknown_answer_is_asked_again(tmp_path):
    session = _generate(tmp_path, _engines(neon=_FakeEngine("ㄴ", count=1)))
    _vote(session, ["x", "", "A", "9", "2"])
    (vote,) = bte.load_votes(session).values()
    assert (vote["choice"], vote["fabricated"]) == ("a", "both")


def test_summary_maps_votes_back_to_engines(tmp_path):
    session = _generate(tmp_path)
    ids = [p["id"] for p in bte.load_pairs(session)]
    answers = []
    for pid in ids[:3]:  # Neon 3승, Claude 글만 지어냄
        answers += [_side(session, pid, NEON), _side(session, pid, CLAUDE)]
    answers += [_side(session, ids[3], CLAUDE), "2"]
    answers += ["=", "?"]
    _vote(session, answers)
    s = bte.summarize(session)
    assert s["wins"] == {NEON: 3, CLAUDE: 1}
    assert (s["ties"], s["voted"], s["total"]) == (1, 5, 5)
    assert s["fabricated"] == {NEON: 1, CLAUDE: 4}
    assert s["fabrication_judged"] == 4
    assert s["p_value"] == pytest.approx(0.625)


@pytest.mark.parametrize("wins,losses,expected", [(0, 0, 1.0), (5, 5, 1.0), (12, 3, 0.03515625), (0, 5, 0.0625)])
def test_sign_test(wins, losses, expected):
    assert bte.sign_test(wins, losses) == pytest.approx(expected)


def test_report_stays_closed_until_voting_is_finished(tmp_path):
    session = _generate(tmp_path)
    _vote(session, ["a", "0", "q"])
    closed = bte.report(session)
    assert NEON not in closed and "1/5" in closed
    assert NEON in bte.report(session, partial=True)


def test_report_shows_failures(tmp_path):
    claude = _FakeEngine("ㅋ", results=[{"error": "시간 초과"}])
    session = _generate(tmp_path, _engines(claude=claude), rounds=2)
    _vote(session, ["a", "0"] * 5)
    assert "실패 1/2" in bte.report(session)


def test_generation_leaves_queue_and_history_alone(tmp_path, monkeypatch):
    queue, history = tmp_path / "queue.json", tmp_path / "history.jsonl"
    save_queue(queue, empty_queue())
    before = queue.read_bytes()
    monkeypatch.setattr(bte, "QUEUE_PATH", queue)
    monkeypatch.setattr(ideas_history, "HISTORY_PATH", history)
    assert bte.default_keywords() == bte.DEFAULT_TIP_KEYWORDS
    _generate(tmp_path)
    assert queue.read_bytes() == before and not history.exists()


def test_main_refuses_to_start_when_an_engine_is_missing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bte, "EVAL_DIR", tmp_path / "eval")
    monkeypatch.setattr(bte, "build_provider",
                        lambda e: (None, type("S", (), {"message": f"{e} not found"})()))
    assert bte.main(["generate"]) == 1
    assert "not found" in capsys.readouterr().out
    assert not (tmp_path / "eval").exists()


def test_main_uses_latest_session_and_explains_when_none(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bte, "EVAL_DIR", tmp_path)
    assert bte.main(["report"]) == 1
    assert "generate" in capsys.readouterr().out
    for name in ("20261201-000000", "20261202-000000"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "pairs.json").write_text(json.dumps([{"id": name, "a": "1", "b": "2"}]))
    assert bte.latest_session().name == "20261202-000000"
