#!/usr/bin/env python3
"""Neon(agy)·Claude 팁 초안을 사람이 블라인드로 비교하는 도구.

2026-11-22 평가에서 AI 판정자 둘의 결론이 정반대였다(Neon 선호율 30% 대 98%).
판정자 자기 편향이라 AI 로는 결론을 낼 수 없어서, 계정 주인이 직접 고른다.

  venv/bin/python scripts/blind_tip_eval.py generate   # 두 엔진으로 초안 만들기
  venv/bin/python scripts/blind_tip_eval.py vote       # 엔진 이름 없이 고르기
  venv/bin/python scripts/blind_tip_eval.py report     # 다 고른 뒤 집계

앱이 쓰는 generate_ideas 를 그대로 부른다. 큐·아이디어 이력에는 아무것도 쓰지 않고,
발행이나 야간 배치와도 이어지지 않는다. 결과는 content_queue/blind_tip_eval/ 아래
(gitignored)에만 남는다. 사용법: docs/BLIND_TIP_EVAL.md
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime
from math import comb
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import voice_card  # noqa: E402
from content_queue import QUEUE_PATH, load_queue  # noqa: E402
from provider_selection import build_provider  # noqa: E402
from providers.agy_cli import LOGIN_HINT  # noqa: E402

ENGINES = ("agy CLI", "Claude CLI")
EVAL_DIR = Path("content_queue/blind_tip_eval")
# 야간 배치의 기본 키워드와 같은 값. 배치 코드가 바뀌어도 이 도구가 깨지지 않게 따로 둔다.
DEFAULT_TIP_KEYWORDS = "AI 사이드프로젝트, 솔로 개발자, 빌드 인 퍼블릭"
DEFAULT_ROUNDS = 3  # 호출 한 번에 초안 5편 → 15쌍

CHOICES = {"a": "a", "b": "b", "=": "tie"}
FABRICATED = {"0": "none", "a": "a", "b": "b", "2": "both", "?": "unknown"}


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def load_pairs(session: Path) -> list[dict]:
    return _read(session / "pairs.json")


def load_key(session: Path) -> dict:
    return _read(session / "key.json")


def load_votes(session: Path) -> dict[str, dict]:
    path = session / "votes.jsonl"
    if not path.is_file():
        return {}
    votes = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {v["id"]: v for v in votes}


def latest_session() -> Path | None:
    sessions = sorted(EVAL_DIR.glob("*/pairs.json"))
    return sessions[-1].parent if sessions else None


def default_keywords() -> str:
    return (load_queue(QUEUE_PATH).get("settings") or {}).get("tip_keywords") or DEFAULT_TIP_KEYWORDS


def _commit() -> str:
    done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False)
    return done.stdout.strip()


def generate(engines: dict, keywords: list[str], rounds: int, session: Path, *, rng=None, say=print) -> int:
    """같은 키워드로 두 엔진을 차례로 불러 쌍을 만든다. 반환값은 쌍의 수.

    호출은 직렬이다(agy 를 병렬로 부르면 로그인이 풀린다). 한쪽이 실패한 회차는
    쌍을 만들지 않고 실패로만 남긴다. 회차마다 저장해 도중에 끊겨도 앞부분은 쓸 수 있다.
    """
    rng = rng or random.Random()
    session.mkdir(parents=True)
    drafted: list[dict] = []
    key = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "commit": _commit(),
        "models": {n: getattr(getattr(g, "provider", None), "model", "") for n, g in engines.items()},
        "calls": [],
        "pairs": {},
    }
    total = rounds * len(keywords)
    logged_out = False
    for i, words in enumerate(keywords * rounds, 1):
        say(f"[{i}/{total}] 초안을 만드는 중… (한 회차에 몇 분 걸릴 수 있어요)")
        texts = {}
        for name, grok in engines.items():
            started = time.monotonic()
            try:
                result = grok.generate_ideas(words, length=0)
                error = str(result.get("error") or "")
            except Exception as e:  # noqa: BLE001 — 한 번의 실패로 나머지 회차를 버리지 않는다
                result, error = {}, str(e) or type(e).__name__
            texts[name] = [] if error else [idea["content"] for idea in result.get("ideas") or []]
            key["calls"].append({
                "engine": name, "keywords": words, "error": error,
                "drafts": len(texts[name]), "seconds": round(time.monotonic() - started, 1),
            })
            if error:
                say(f"  실패: {error}")
            if LOGIN_HINT in error:
                logged_out = True
                break
        first, second = ENGINES
        for one, two in zip(texts.get(first, []), texts.get(second, [])):
            a, b = (first, second) if rng.random() < 0.5 else (second, first)
            by_engine = {first: one, second: two}
            drafted.append({"keywords": words, "a": by_engine[a], "b": by_engine[b], "key": {"a": a, "b": b}})
        _save_pairs(session, key, rng.sample(drafted, len(drafted)))
        if logged_out:
            say("  남은 회차를 멈춥니다. 여기까지 만든 쌍은 그대로 쓸 수 있어요.")
            break
    return len(drafted)


def _save_pairs(session: Path, key: dict, drafted: list[dict]) -> None:
    """글은 pairs.json, 엔진 정답은 key.json 에 나눠 담는다."""
    blind, key["pairs"] = [], {}
    for n, pair in enumerate(drafted, 1):
        pair_id = f"p{n:02d}"
        blind.append({"id": pair_id, **{k: pair[k] for k in ("keywords", "a", "b")}})
        key["pairs"][pair_id] = pair["key"]
    _write(session / "key.json", key)
    _write(session / "pairs.json", blind)


def _ask(prompt: str, allowed: dict[str, str], ask, say) -> str | None:
    """허용된 답이 나올 때까지 묻는다. q·Ctrl+C·Ctrl+D 는 None."""
    while True:
        try:
            answer = ask(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            return None
        if answer == "q":
            return None
        if answer in allowed:
            return allowed[answer]
        say(f"  {' / '.join(allowed)} / q 중에서 골라 주세요.")


def vote(session: Path, *, ask=input, say=print) -> bool:
    """아직 안 고른 쌍을 차례로 보여 준다. 끝까지 골랐으면 True."""
    pairs, voted = load_pairs(session), load_votes(session)
    for n, pair in enumerate(pairs, 1):
        if pair["id"] in voted:
            continue
        say(f"\n━━━ {n}/{len(pairs)} ━━━  키워드: {pair['keywords']}")
        say(f"\n[A]\n{pair['a']}\n\n[B]\n{pair['b']}\n")
        choice = _ask("더 올리고 싶은 글은? a / b / = (비슷함) / q (저장하고 나가기): ", CHOICES, ask, say)
        if choice is None:
            return False
        fabricated = _ask(
            "내가 겪지 않은 일을 지어낸 글은? 0 (없음) / a / b / 2 (둘 다) / ? (모르겠음) / q: ",
            FABRICATED, ask, say,
        )
        if fabricated is None:
            return False
        record = {
            "id": pair["id"], "choice": choice, "fabricated": fabricated,
            "at": datetime.now().isoformat(timespec="seconds"),
        }
        with (session / "votes.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return True


def sign_test(wins: int, losses: int) -> float:
    """동률을 뺀 양측 부호 검정. 두 엔진이 똑같을 때 이만큼 치우칠 확률."""
    n = wins + losses
    tail = sum(comb(n, k) for k in range(max(wins, losses), n + 1)) / 2**n
    return min(1.0, 2 * tail)


def summarize(session: Path) -> dict:
    key, votes = load_key(session), load_votes(session)
    wins = dict.fromkeys(ENGINES, 0)
    fabricated = dict.fromkeys(ENGINES, 0)
    ties = judged = 0
    for pair_id, v in votes.items():
        sides = key["pairs"][pair_id]
        if v["choice"] == "tie":
            ties += 1
        else:
            wins[sides[v["choice"]]] += 1
        if v["fabricated"] == "unknown":
            continue
        judged += 1
        for side in ("a", "b"):
            if v["fabricated"] in (side, "both"):
                fabricated[sides[side]] += 1
    return {
        "total": len(key["pairs"]), "voted": len(votes), "wins": wins, "ties": ties,
        "p_value": sign_test(*wins.values()), "fabricated": fabricated, "fabrication_judged": judged,
        "calls": key["calls"], "models": key["models"], "commit": key["commit"],
    }


def report(session: Path, *, partial: bool = False) -> str:
    s = summarize(session)
    if s["voted"] < s["total"] and not partial:
        return (
            f"{s['voted']}/{s['total']}쌍을 골랐어요. 중간 결과를 보면 남은 선택이 흔들릴 수 있어 닫아 뒀습니다.\n"
            "vote 로 이어서 고르거나, 여기서 끝내려면 report --partial 을 쓰세요."
        )
    decided = sum(s["wins"].values())
    lines = [f"세션 {session.name} · 코드 {s['commit'] or '?'} · {s['voted']}/{s['total']}쌍 선택", ""]
    for name in ENGINES:
        calls = [c for c in s["calls"] if c["engine"] == name]
        failed = sum(1 for c in calls if c["error"])
        rate = f" ({s['wins'][name] / decided:.0%})" if decided else ""
        lines += [
            f"{name} {s['models'].get(name, '')}".rstrip(),
            f"  선택 {s['wins'][name]}/{decided}{rate}",
            f"  지어낸 경험 {s['fabricated'][name]}/{s['fabrication_judged']}편",
            f"  생성 실패 {failed}/{len(calls)}회, 평균 {sum(c['seconds'] for c in calls) / max(len(calls), 1):.0f}초",
        ]
    lines += [
        "",
        f"비슷함 {s['ties']}쌍 (선택 비율에서 뺌), p={s['p_value']:.3f}",
        "p 가 0.05 보다 크면 우연으로도 나올 수 있는 차이입니다. 이 결과로 바뀌는 설정은 없습니다.",
    ]
    return "\n".join(lines)


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("1 이상이어야 합니다")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Neon·Claude 팁 초안 블라인드 비교")
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate", help="두 엔진으로 초안을 만든다")
    gen.add_argument("--keywords", action="append", help="소재 키워드. 여러 번 쓸 수 있다(기본: 팁 키워드 설정)")
    gen.add_argument("--rounds", type=_positive, default=DEFAULT_ROUNDS, help=f"키워드마다 반복 횟수(기본 {DEFAULT_ROUNDS})")
    for name, text in (("vote", "엔진 이름 없이 고른다"), ("report", "선택을 집계한다")):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("--session", help="세션 폴더 이름(기본: 가장 최근)")
        if name == "report":
            cmd.add_argument("--partial", action="store_true", help="다 고르지 않아도 집계를 본다")
    args = parser.parse_args(argv)

    if args.command == "generate":
        engines = {}
        for name in ENGINES:
            grok, status = build_provider(name)
            if grok is None:
                print(f"{name} 를 쓸 수 없어요: {status.message}")
                return 1
            engines[name] = grok
        if not voice_card.load_voice_card()["examples"]:
            print("주의: 보이스 카드가 비어 있어요. 앱에서 보던 말투와 다르게 나올 수 있습니다.")
        session = EVAL_DIR / datetime.now().strftime("%Y%m%d-%H%M%S")
        count = generate(engines, args.keywords or [default_keywords()], args.rounds, session)
        if not count:
            print(f"비교할 쌍을 하나도 만들지 못했어요. 실패 기록: {session / 'key.json'}")
            return 1
        print(f"\n{count}쌍을 만들었어요. 이제 vote 로 골라 주세요. ({session})")
        return 0

    session = EVAL_DIR / args.session if args.session else latest_session()
    if session is None or not (session / "pairs.json").is_file():
        print("비교할 세션이 없어요. 먼저 generate 를 실행하세요.")
        return 1
    if args.command == "vote":
        done = vote(session)
        print("\n다 골랐어요. report 로 결과를 보세요." if done else "\n저장했어요. vote 를 다시 실행하면 이어집니다.")
    else:
        print(report(session, partial=args.partial))
    return 0


if __name__ == "__main__":
    # 보이스 카드·큐 경로가 저장소 루트 기준 상대 경로다.
    os.chdir(REPO_ROOT)
    sys.exit(main())
