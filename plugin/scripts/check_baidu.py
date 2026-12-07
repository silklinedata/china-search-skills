"""Check one web page for Baidu: title, description, headings, mobile signals, and whether Baiduspider may crawl it.

    python3 check_baidu.py https://example.com/page --keyword 咖啡机
    python3 check_baidu.py page.html --keyword 咖啡机 --json

Reads one page (and the site's robots.txt for a URL), at most two requests. Exit status 1 when something must be
fixed. Free, no key.
"""
from __future__ import annotations

import argparse
import re
import urllib.error
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

from cnseo import USER_AGENT, Finding, has, length, report, rule, word_checks

P = "baidu"


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title, self.meta, self.links, self.h1, self.imgs, self.text = "", {}, {}, [], [], []
        self._in, self._h1 = "", False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._in = "title"
        elif tag == "meta" and (a.get("name") or a.get("property")):
            self.meta[(a.get("name") or a.get("property")).lower()] = a.get("content", "")
        elif tag == "link" and a.get("rel"):
            self.links[a["rel"].lower()] = a.get("href", "")
        elif tag == "h1":
            self._h1 = True
            self.h1.append("")
        elif tag == "img":
            self.imgs.append(a.get("alt", "").strip())
        elif tag in ("script", "style"):
            self._in = tag

    def handle_endtag(self, tag):
        if tag in ("title", "script", "style"):
            self._in = ""
        elif tag == "h1":
            self._h1 = False

    def handle_data(self, data):
        if self._in == "title":
            self.title += data
        elif self._in in ("script", "style"):
            return
        else:
            self.text.append(data)
            if self._h1:
                self.h1[-1] += data


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        charset = r.headers.get_content_charset() or (re.search(rb'charset=["\']?([\w-]+)', raw[:2048]) or [None, b"utf-8"])[1].decode()
    return raw.decode(charset, errors="replace")


def baiduspider_allowed(url: str) -> bool | None:
    rp = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(urljoin(url, "/robots.txt"), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            rp.parse(r.read().decode("utf-8", errors="replace").splitlines())
    except urllib.error.HTTPError as e:
        return True if e.code == 404 else None
    except OSError:
        return None
    return rp.can_fetch("Baiduspider", url)


def check(html: str, keyword: str = "", url: str = "", robots_ok: bool | None = True) -> list[Finding]:
    p = Page()
    p.feed(html)
    out: list[Finding] = []
    title = re.sub(r"\s+", " ", p.title).strip()
    r, lo = rule(P, "title_max"), rule(P, "title_min")
    n = length(title)
    if not title:
        out.append(Finding("fix", "title", "页面没有 <title>", r["source"]))
    elif n > r["value"]:
        out.append(Finding("improve", "title_max", f"标题 {n} 字，百度约显示 {r['value']} 字，后面被截断", r["source"]))
    elif n < lo["value"]:
        out.append(Finding("improve", "title_min", f"标题只有 {n} 字，说不清这页讲什么", lo["source"]))
    else:
        out.append(Finding("ok", "title", f"标题 {n} 字"))
    parts = [s.strip() for s in re.split(r"[-_|｜，,、·—\s]+", title) if s.strip()]
    rep = rule(P, "title_word_repeat_max")
    dup = sorted({s for s in parts if parts.count(s) >= rep["value"]})
    if dup:
        out.append(Finding("improve", "title_repeat", f"标题里重复：{'、'.join(dup)}（像堆关键词）", rep["source"]))

    desc = p.meta.get("description", "").strip()
    dlo, dhi = rule(P, "description_min"), rule(P, "description_max")
    if not desc:
        out.append(Finding("improve", "description", "没有 meta description：百度会自己从正文摘一段", dlo["source"]))
    elif length(desc) < dlo["value"]:
        out.append(Finding("improve", "description_min", f"description 只有 {length(desc)} 字", dlo["source"]))
    elif length(desc) > dhi["value"]:
        out.append(Finding("improve", "description_max", f"description {length(desc)} 字，约 {dhi['value']} 字以后被截断", dhi["source"]))
    else:
        out.append(Finding("ok", "description", f"description {length(desc)} 字"))

    if keyword:
        for where, text in (("标题", title), ("description", desc), ("H1", " ".join(p.h1))):
            level = "ok" if has(text, keyword) else "improve"
            out.append(Finding(level, f"keyword_in_{where}", f"{where}{'里有' if level == 'ok' else '里没有'}「{keyword}」"))

    if len(p.h1) != 1:
        out.append(Finding("improve", "h1", f"页面有 {len(p.h1)} 个 H1，一页一个最清楚"))
    robots = p.meta.get("robots", "") + "," + p.meta.get("baiduspider", "")
    if "noindex" in robots.lower():
        out.append(Finding("fix", "noindex", "页面写了 noindex：百度不会收录"))
    if "viewport" not in p.meta:
        out.append(Finding("improve", "viewport", "没有 viewport：手机上按电脑页显示，百度移动搜索会降权"))
    if "applicable-device" not in p.meta:
        out.append(Finding("improve", "applicable_device", "没有 <meta name=\"applicable-device\" content=\"pc,mobile\">：自适应页面写上它，百度就知道这页手机能看"))
    if "canonical" not in p.links:
        out.append(Finding("improve", "canonical", "没有 canonical：同一内容有几个网址时百度不知道收哪个"))
    if p.imgs:
        missing = sum(1 for a in p.imgs if not a)
        if missing:
            out.append(Finding("improve", "img_alt", f"{len(p.imgs)} 张图里 {missing} 张没有 alt 文字"))
    if url and urlparse(url).scheme != "https":
        out.append(Finding("improve", "https", "不是 https：百度优先展示 https 页面"))
    if robots_ok is False:
        out.append(Finding("fix", "robots_txt", "robots.txt 不让 Baiduspider 爬这个网址"))
    elif robots_ok is None:
        out.append(Finding("improve", "robots_txt", "没读到 robots.txt，没法确认百度能不能爬"))

    out += word_checks("\n".join((title, desc, " ".join(p.text))), "页面文字", offsite=False)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("page", help="a URL, or a saved .html file")
    ap.add_argument("--keyword", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.page.startswith(("http://", "https://")):
        html, robots_ok = fetch(a.page), baiduspider_allowed(a.page)
        url = a.page
    else:
        html, robots_ok, url = Path(a.page).read_text(encoding="utf-8", errors="replace"), True, ""
    return report(f"百度页面体检 {a.page}", check(html, a.keyword, url, robots_ok), a.json)


if __name__ == "__main__":
    raise SystemExit(main())
