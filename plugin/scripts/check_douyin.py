"""Check a Douyin post before publishing: title, description with #topics, and the voice-over script.

    python3 check_douyin.py --title "..." --description "..." --script voiceover.txt --keyword 粉底液
    python3 check_douyin.py --title "..." --description "..." --images --keyword 粉底液   # an image post

Douyin search reads the title, the description, the topics and what is said and shown in the video, so the
search word belongs in all of them and early in the voice-over. Exit status 1 when something must be fixed.
Free, no key, nothing leaves your machine.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from cnseo import Finding, first_index, has, length, report, rule, topics, word_checks

P = "douyin"


def check(title: str, description: str, script: str = "", keyword: str = "", images: bool = False) -> list[Finding]:
    out: list[Finding] = []
    r = rule(P, "image_title_max" if images else "video_title_max")
    n = length(title)
    if n > r["value"]:
        out.append(Finding("fix", "title_max", f"标题 {n} 字，超过{'图文' if images else '视频'}标题 {r['value']} 字的上限", r["source"]))
    elif not title:
        out.append(Finding("improve", "title_max", "没有标题：标题是搜索最先匹配的地方", r["source"]))
    else:
        out.append(Finding("ok", "title_max", f"标题 {n} 字"))

    r = rule(P, "description_max")
    n = length(description)
    if n > r["value"]:
        out.append(Finding("fix", "description_max", f"描述连话题 {n} 字，超过 {r['value']} 字的上限", r["source"]))
    else:
        out.append(Finding("ok", "description_max", f"描述连话题 {n} 字"))

    tags = topics(description)
    t = rule(P, "topics_max")
    if len(tags) > t["value"]:
        out.append(Finding("improve", "topics_max", f"{len(tags)} 个话题，留 3 到 {t['value']} 个", t["source"]))
    elif not tags:
        out.append(Finding("improve", "topics_max", "描述里没有 #话题", t["source"]))

    if keyword:
        for where, text in (("标题", title), ("描述", description)):
            if has(text, keyword):
                out.append(Finding("ok", f"keyword_in_{where}", f"{where}里有「{keyword}」"))
            else:
                out.append(Finding("improve", f"keyword_in_{where}", f"{where}里没有搜索词「{keyword}」"))
        if keyword not in tags:
            out.append(Finding("improve", "keyword_topic", f"话题里没有 #{keyword}：加一个和搜索词一字不差的话题", t["source"]))
        if script:
            h = rule(P, "hook_chars")
            first = re.split(r"[。！？!?\n]", script.strip(), maxsplit=1)[0]
            i = first_index(script, keyword)
            if 0 <= i < max(h["value"], length(first)):
                out.append(Finding("ok", "hook", f"口播开头就说了「{keyword}」"))
            else:
                where = "口播里没说" if i < 0 else f"口播第 {i + 1} 字才说"
                out.append(Finding("improve", "hook", f"{where}「{keyword}」：放进第一句（约前 3 秒），搜索会读语音和字幕", h["source"]))

    out += word_checks("\n".join((title, description, script)), "标题、描述或口播")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--title", default="")
    ap.add_argument("--description", default="", help="the description with #topics, or @file to read it from a file")
    ap.add_argument("--script", default="", help="voice-over or subtitle text file")
    ap.add_argument("--keyword", default="")
    ap.add_argument("--images", action="store_true", help="an image post (20-character title)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    desc = Path(a.description[1:]).read_text(encoding="utf-8") if a.description.startswith("@") else a.description
    script = Path(a.script).read_text(encoding="utf-8") if a.script else ""
    return report("抖音作品体检", check(a.title, desc, script, a.keyword, a.images), a.json)


if __name__ == "__main__":
    raise SystemExit(main())
