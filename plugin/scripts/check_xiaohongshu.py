"""Check a Xiaohongshu (RedNote) note draft before posting: will search find it, and will it be held back?

    python3 check_xiaohongshu.py draft.txt --keyword 防晒霜
    python3 check_xiaohongshu.py --title "..." --body "..." --keyword 防晒霜 --json

A draft file has the title on its first line and the body (with #topics) after it. Exit status 1 when something
must be fixed. Free, no key, nothing leaves your machine.
"""
from __future__ import annotations

import argparse

from cnseo import Finding, count, first_index, has, length, read_input, report, rule, split_draft, topics, word_checks

P = "xiaohongshu"


def check(title: str, body: str, keyword: str = "") -> list[Finding]:
    out: list[Finding] = []
    r = rule(P, "title_max")
    n = length(title)
    if not title:
        out.append(Finding("fix", "title_max", "没有标题：搜索主要匹配标题", r["source"]))
    elif n > r["value"]:
        out.append(Finding("fix", "title_max", f"标题 {n} 字，超过 {r['value']} 字的上限（emoji 和标点都算）", r["source"]))
    else:
        ideal = rule(P, "title_ideal_max")
        if n > ideal["value"]:
            out.append(Finding("improve", "title_ideal_max", f"标题 {n} 字，信息流里约 {ideal['value']} 字以后会被截断", ideal["source"]))
        else:
            out.append(Finding("ok", "title_max", f"标题 {n} 字"))

    r = rule(P, "body_max")
    n = length(body)
    if n > r["value"]:
        out.append(Finding("fix", "body_max", f"正文连话题 {n} 字，超过 {r['value']} 字的上限", r["source"]))
    else:
        out.append(Finding("ok", "body_max", f"正文连话题 {n} 字"))

    if keyword:
        r = rule(P, "keyword_in_first")
        if has(title, keyword):
            out.append(Finding("ok", "keyword_in_title", f"标题里有搜索词「{keyword}」"))
        else:
            out.append(Finding("improve", "keyword_in_title", f"标题里没有搜索词「{keyword}」：搜这个词的人最先看标题", r["source"]))
        i = first_index(body, keyword)
        if 0 <= i < r["value"]:
            out.append(Finding("ok", "keyword_in_first", f"正文第 {i + 1} 字就出现「{keyword}」"))
        else:
            where = "正文里没有" if i < 0 else f"正文第 {i + 1} 字才出现"
            out.append(Finding("improve", "keyword_in_first", f"{where}「{keyword}」，前 {r['value']} 字里再说一次", r["source"]))
        if keyword not in topics(body):
            out.append(Finding("improve", "keyword_topic", f"话题里没有 #{keyword}：加一个和搜索词一字不差的话题", r["source"]))

    tags = topics(body)
    lo, hi = rule(P, "topics_min"), rule(P, "topics_max")
    if len(tags) < lo["value"]:
        out.append(Finding("improve", "topics_min", f"只有 {len(tags)} 个话题，加到 {lo['value']} 到 5 个人们真会搜的词", lo["source"]))
    elif len(tags) > hi["value"]:
        out.append(Finding("improve", "topics_max", f"{len(tags)} 个话题太多，像堆词，留 {hi['value']} 个以内", hi["source"]))
    else:
        out.append(Finding("ok", "topics", f"{len(tags)} 个话题"))
    if keyword and count(body, keyword) > 8:
        out.append(Finding("improve", "stuffing", f"「{keyword}」在正文出现 {count(body, keyword)} 次，像堆关键词"))

    out += word_checks(title + "\n" + body, "标题或正文")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("draft", nargs="?", help="draft file: title on the first line, body after; - for stdin")
    ap.add_argument("--title")
    ap.add_argument("--body")
    ap.add_argument("--keyword", default="", help="the search word the note should be found by")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    title, body = (a.title or "", a.body or "") if a.title is not None or a.body is not None else split_draft(read_input(a.draft))
    return report("小红书笔记体检", check(title, body, a.keyword), a.json)


if __name__ == "__main__":
    raise SystemExit(main())
