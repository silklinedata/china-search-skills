"""What already ranks for a keyword on Xiaohongshu, Douyin or WeChat, and what the winners have in common.

    python3 competitors.py xiaohongshu 防晒霜 --limit 20 --max-usd 0.20
    python3 competitors.py douyin 粉底液 --csv top.csv

Reads the top search results and reports: how long their titles are, how many put the keyword in the title, which
topics they carry, typical engagement, and the ten with the most engagement (title, numbers, link). --csv writes
every result. Live data from Silkline Data (SILKLINE_API_KEY, paid per record); nothing is sent that could pass --max-usd.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter

from cnseo import Budget, Silkline, has, length, median, note_tags, topics

ENDPOINT = {"xiaohongshu": "xiaohongshu/search", "douyin": "douyin/search", "wechat": "wechat/search"}


def normalise(platform: str, r: dict) -> dict:
    """One row per result with the same columns on every platform."""
    if platform == "xiaohongshu":
        return {"title": r.get("title") or "", "topics": note_tags(r), "likes": r.get("likes") or 0,
                "saves": r.get("collects") or 0, "comments": r.get("comments") or 0, "shares": r.get("shares") or 0,
                "reads": None, "format": r.get("noteType"), "published": r.get("publishedAt"), "url": r.get("url")}
    if platform == "douyin":
        text = r.get("description") or ""
        return {"title": re.split(r"\s#", text, maxsplit=1)[0].strip(), "topics": r.get("hashtags") or topics(text),
                "likes": r.get("likeCount") or 0, "saves": r.get("collectCount") or 0, "comments": r.get("commentCount") or 0,
                "shares": r.get("shareCount") or 0, "reads": None, "format": f"{round(r['durationSeconds'])}s" if r.get("durationSeconds") else None,
                "published": r.get("createdAt"), "url": r.get("url")}
    return {"title": r.get("title") or "", "topics": [], "likes": 0, "saves": 0, "comments": 0, "shares": 0,
            "reads": r.get("readCount"), "format": r.get("accountName"), "published": r.get("publishedAt"), "url": r.get("url")}


def engagement(row: dict) -> int:
    return row["reads"] or 0 if row["reads"] is not None else row["likes"] + row["saves"] + row["comments"] + row["shares"]


def summarise(keyword: str, rows: list[dict]) -> dict:
    if not rows:
        return {"results": 0}
    tags = Counter(t for r in rows for t in set(r["topics"]))
    lengths = [length(r["title"]) for r in rows if r["title"]]
    return {
        "results": len(rows),
        "title_length_median": median(lengths),
        "title_length_range": [min(lengths), max(lengths)] if lengths else None,
        "keyword_in_title_share": round(sum(has(r["title"], keyword) for r in rows) / len(rows), 2),
        "engagement_median": median([engagement(r) for r in rows]),
        "top_topics": tags.most_common(15),
        "top": sorted(rows, key=engagement, reverse=True)[:10],
    }


def show(platform: str, keyword: str, s: dict, spent: float) -> None:
    print(f"{platform} 搜「{keyword}」排在前面的 {s['results']} 条")
    if not s["results"]:
        print(f"花费 ${spent:.4f}")
        return
    lo, hi = s["title_length_range"] or (0, 0)
    print(f"  标题字数：中位 {s['title_length_median']:.0f}，最短 {lo}，最长 {hi}")
    print(f"  标题里带「{keyword}」的占 {s['keyword_in_title_share']:.0%}")
    unit = "阅读" if platform == "wechat" else "互动（赞+藏+评+转）"
    print(f"  {unit}中位数 {s['engagement_median']:,.0f}")
    if s["top_topics"]:
        print("  常见话题：" + "、".join(f"#{t}({n})" for t, n in s["top_topics"]))
    print("  互动最高的 10 条：")
    for r in s["top"]:
        print(f"    {engagement(r):>9,}  {r['title'][:40]}  {r['url']}")
    print(f"花费 ${spent:.4f}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("platform", choices=sorted(ENDPOINT))
    ap.add_argument("keyword")
    ap.add_argument("--limit", type=int, default=20, help="results to read, 1 to 100")
    ap.add_argument("--max-usd", type=float, default=0.30, help="never spend past this (default 0.30)")
    ap.add_argument("--csv", help="write every result to this CSV file")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    api = Silkline(a.max_usd)
    try:
        raw = api.call(ENDPOINT[a.platform], {"keyword": a.keyword}, max(1, min(100, a.limit)))
    except Budget as e:
        raise SystemExit(f"Not sent: {e}. Raise --max-usd or lower --limit.")
    rows = [normalise(a.platform, r) for r in raw]
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["title"])
            w.writeheader()
            w.writerows({**r, "topics": " ".join(r["topics"])} for r in rows)
    s = summarise(a.keyword, rows)
    if a.json:
        print(json.dumps({"platform": a.platform, "keyword": a.keyword, **s, "spent_usd": api.spent}, ensure_ascii=False, indent=2))
    else:
        show(a.platform, a.keyword, s, api.spent)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
