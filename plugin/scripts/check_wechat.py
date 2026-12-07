"""Check a WeChat Official Account article before publishing, for WeChat Search (搜一搜).

    python3 check_wechat.py article.txt --digest "..." --keyword 咖啡
    python3 check_wechat.py article.txt --keyword 咖啡 --json

The article file has the title on its first line and the body after it. Search matches the account name and
intro, the title, the digest and the body; clickbait titles are treated as cheating. Exit status 1 when something
must be fixed. Free, no key, nothing leaves your machine.
"""
from __future__ import annotations

import argparse

from cnseo import Finding, count, first_index, has, hits, length, read_input, report, rule, split_draft, word_checks

P = "wechat"


def check(title: str, body: str, digest: str = "", keyword: str = "") -> list[Finding]:
    out: list[Finding] = []
    r = rule(P, "title_max")
    n = length(title)
    if n > r["value"]:
        out.append(Finding("fix", "title_max", f"标题 {n} 字，超过 {r['value']} 字的上限", r["source"]))
    else:
        v = rule(P, "title_search_visible")
        if n > v["value"]:
            out.append(Finding("improve", "title_search_visible", f"标题 {n} 字，搜索结果里 {v['value']} 字以后会被截断", v["source"]))
        else:
            out.append(Finding("ok", "title_max", f"标题 {n} 字"))

    c = rule(P, "clickbait")
    bait = hits(title, c["words"])
    if bait:
        out.append(Finding("fix", "clickbait", f"标题有标题党的词：{'、'.join(bait)}（微信按作弊处理）", c["source"]))

    d = rule(P, "digest_max")
    if not digest:
        out.append(Finding("improve", "digest", "没写摘要：不写会取正文开头，搜索也匹配摘要，自己写一句带搜索词的", d["source"]))
    elif length(digest) > d["value"]:
        out.append(Finding("fix", "digest_max", f"摘要 {length(digest)} 字，超过 {d['value']} 字的上限", d["source"]))

    if keyword:
        k = rule(P, "keyword_in_title_first")
        i = first_index(title, keyword)
        if 0 <= i < k["value"]:
            out.append(Finding("ok", "keyword_in_title", f"标题第 {i + 1} 字就出现「{keyword}」"))
        else:
            where = "标题里没有" if i < 0 else f"标题第 {i + 1} 字才出现"
            out.append(Finding("improve", "keyword_in_title", f"{where}「{keyword}」，放进前 {k['value']} 字", k["source"]))
        j = first_index(body, keyword)
        if not 0 <= j < 100:
            out.append(Finding("improve", "keyword_in_body", f"正文前 100 字没有「{keyword}」", k["source"]))
        if digest and not has(digest, keyword):
            out.append(Finding("improve", "keyword_in_digest", f"摘要里没有「{keyword}」", d["source"]))
        dm = rule(P, "density_max_pct")
        total = length(body)
        if total:
            pct = 100 * count(body, keyword) * length(keyword) / total
            if pct > dm["value"]:
                out.append(Finding("improve", "density", f"「{keyword}」占正文 {pct:.1f}%，超过 {dm['value']}% 像堆词", dm["source"]))

    out += word_checks("\n".join((title, digest, body)), "标题、摘要或正文", offsite=False)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("article", nargs="?", help="title on the first line, body after; - for stdin")
    ap.add_argument("--digest", default="")
    ap.add_argument("--keyword", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    title, body = split_draft(read_input(a.article))
    return report("公众号文章体检（搜一搜）", check(title, body, a.digest, a.keyword), a.json)


if __name__ == "__main__":
    raise SystemExit(main())
