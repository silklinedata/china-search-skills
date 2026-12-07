"""What people type into Baidu after a seed word: Baidu's own suggestions, widened with common question words.

    python3 baidu_suggest.py 咖啡机
    python3 baidu_suggest.py 咖啡机 --expand --json

Without --expand it asks once. With --expand it also asks for the seed followed by each of a few question words
(怎么, 哪个好, 推荐 and so on), one request a second, and merges the answers: these are long-tail searches to write
pages and notes for. Free, no key.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request

from cnseo import USER_AGENT

EXPAND = ["怎么", "哪个好", "推荐", "多少钱", "排行", "和", "是什么", "教程"]


def suggest(word: str) -> list[str]:
    url = "https://www.baidu.com/sugrec?" + urllib.parse.urlencode({"prod": "pc", "wd": word})
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=20) as r:
        return parse(json.load(r))


def parse(answer: dict) -> list[str]:
    return [g["q"] for g in answer.get("g") or [] if g.get("q")]


def collect(seed: str, expand: bool, ask=suggest, pause: float = 1.0) -> dict[str, list[str]]:
    """Suggestions per query asked, in order; a query that fails is recorded as empty."""
    queries = [seed] + ([f"{seed}{w}" for w in EXPAND] if expand else [])
    out: dict[str, list[str]] = {}
    for i, q in enumerate(queries):
        if i:
            time.sleep(pause)
        try:
            out[q] = ask(q)
        except OSError:
            out[q] = []
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("seed")
    ap.add_argument("--expand", action="store_true", help=f"also ask seed+{'/'.join(EXPAND)}")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    got = collect(a.seed, a.expand)
    merged = list(dict.fromkeys(s for v in got.values() for s in v))
    if a.json:
        print(json.dumps({"seed": a.seed, "by_query": got, "all": merged}, ensure_ascii=False, indent=2))
    else:
        print(f"百度联想词：{a.seed}（问了 {len(got)} 次，去重后 {len(merged)} 个）")
        for s in merged:
            print(" ", s)
    return 0 if merged else 1


if __name__ == "__main__":
    raise SystemExit(main())
