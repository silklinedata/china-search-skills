"""How hot a keyword is, and which related words people use, on Xiaohongshu, Douyin, WeChat or Baidu.

    python3 keywords.py douyin 露营 --max-usd 0.10
    python3 keywords.py wechat 露营 --trends 2 --max-usd 1.00   # WeChat Index costs more per word
    python3 keywords.py xiaohongshu 露营 --max-usd 0.10
    python3 keywords.py baidu 露营            # free, no key

xiaohongshu: the top notes for the word, and the topics they carry, weighted by likes (the words that travel with it).
douyin:      hashtags matching the word with their view and creator counts, and any hot-search entries containing it.
wechat:      WeChat Index autocomplete for the word, and the 30-day WeChat Index for it and its first --trends suggestions.
baidu:       Baidu's autocomplete, widened with question words (see baidu_suggest.py). Free.

Xiaohongshu, Douyin and WeChat use live data from Silkline Data (SILKLINE_API_KEY, paid per record); every call is priced
first and none is sent that could take the total past --max-usd. The cost is printed at the end.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

import baidu_suggest
from cnseo import Budget, Silkline, has, note_tags


def xiaohongshu(api: Silkline, seed: str, n: int) -> dict:
    notes = api.call("xiaohongshu/search", {"keyword": seed}, n)
    count, likes = Counter(), Counter()
    for note in notes:
        for t in set(note_tags(note)):
            count[t] += 1
            likes[t] += int(note.get("likes") or 0)
    related = [{"topic": t, "notes": c, "likes": likes[t]} for t, c in count.most_common(30)]
    return {"notes_read": len(notes), "related_topics": related}


def douyin(api: Silkline, seed: str, n: int) -> dict:
    tags = api.call("douyin/hashtagSearch", {"keyword": seed}, n)
    out = {"hashtags": [{"hashtag": t.get("word"), "views": t.get("viewCount"), "creators": t.get("userCount")} for t in tags]}
    try:
        board = api.call("douyin/hot", {}, 50)
        out["hot_search"] = [{"rank": h.get("rank"), "word": h.get("word"), "hot": h.get("hotValue")} for h in board if has(h.get("word") or "", seed)]
    except Budget as e:
        out["hot_search_skipped"] = str(e)
    return out


def wechat(api: Silkline, seed: str, trends: int) -> dict:
    got = api.call("wechat-index/suggestions", {"keywords": [seed]}, 1)
    suggestions = (got[0].get("suggestions") if got else None) or []
    words = list(dict.fromkeys([seed] + [s for s in suggestions if s != seed][:trends]))
    out, trend = {"suggestions": suggestions}, []
    for w in words:
        try:
            rec = api.call("wechat-index/trend", {"keywords": [w]}, 1)
        except Budget as e:
            out["trend_skipped"] = str(e)
            break
        if rec:
            r = rec[0]
            trend.append({k: r.get(k) for k in ("keyword", "latestIndex", "averageIndex", "peakIndex", "peakDate", "startDate", "endDate")})
    out["trend"] = trend
    return out


def show(platform: str, seed: str, data: dict, spent: float | None) -> None:
    print(f"{platform} 关键词：{seed}")
    if platform == "xiaohongshu":
        print(f"  读了 {data['notes_read']} 篇热门笔记，一起出现的话题（篇数、点赞合计）：")
        for r in data["related_topics"]:
            print(f"    #{r['topic']}  {r['notes']} 篇  {r['likes']:,} 赞")
    elif platform == "douyin":
        print("  话题（播放量、参与人数）：")
        for r in data["hashtags"]:
            print(f"    #{r['hashtag']}  {r['views'] or 0:,} 播放  {r['creators'] or 0:,} 人参与")
        hot = data.get("hot_search")
        print("  热搜榜里含这个词的：" + ("、".join(f"第{h['rank']}名 {h['word']}" for h in hot) if hot else "没有"))
    elif platform == "wechat":
        print("  微信指数联想词：" + "、".join(data["suggestions"]))
        for t in data["trend"]:
            print(f"    {t['keyword']}  最新 {t['latestIndex'] or 0:,}  30 天平均 {t['averageIndex'] or 0:,}  峰值 {t['peakIndex'] or 0:,}（{t['peakDate']}）")
    elif platform == "baidu":
        for s in data["all"]:
            print("   ", s)
    for k in ("hot_search_skipped", "trend_skipped"):
        if k in data:
            print(f"  因为花费上限没取：{data[k]}")
    if spent is not None:
        print(f"花费 ${spent:.4f}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("platform", choices=["xiaohongshu", "douyin", "wechat", "baidu"])
    ap.add_argument("seed")
    ap.add_argument("--limit", type=int, default=20, help="notes or hashtags to read (xiaohongshu, douyin)")
    ap.add_argument("--trends", type=int, default=0, help="wechat: also chart this many suggestions (each is one more WeChat Index lookup)")
    ap.add_argument("--max-usd", type=float, default=0.30, help="never spend past this (default 0.30)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.platform == "baidu":
        got = baidu_suggest.collect(a.seed, expand=True)
        data, spent = {"by_query": got, "all": list(dict.fromkeys(s for v in got.values() for s in v))}, None
    else:
        api = Silkline(a.max_usd)
        try:
            data = {"xiaohongshu": lambda: xiaohongshu(api, a.seed, a.limit), "douyin": lambda: douyin(api, a.seed, a.limit),
                    "wechat": lambda: wechat(api, a.seed, a.trends)}[a.platform]()
        except Budget as e:
            raise SystemExit(f"Not sent: {e}. Raise --max-usd or lower --limit.")
        spent = api.spent
    if a.json:
        print(json.dumps({"platform": a.platform, "seed": a.seed, **data, "spent_usd": spent}, ensure_ascii=False, indent=2))
    else:
        show(a.platform, a.seed, data, spent)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
