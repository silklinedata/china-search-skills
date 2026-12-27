"""Shared helpers for the checkers and the live-data scripts. Python standard library only.

Text: `length` counts what a person sees as one character (an emoji with its modifiers is one), which is how the
Xiaohongshu, Douyin and WeChat input boxes count. Findings: every check returns a list of `Finding`, printed as a
short report or as JSON with --json. Live data: `Silkline` calls https://api.silklinedata.com with the key in
SILKLINE_API_KEY; without a key it stops and says where to get one, and it refuses a call whose worst-case cost
passes the --max-usd cap.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

RULES = json.loads((Path(__file__).with_name("rules.json")).read_text(encoding="utf-8"))
USER_AGENT = "china-search-skills/1.0 (+https://silklinedata.com/docs/install)"

_JOINERS = {0x200D, 0xFE0F, 0xFE0E, 0x20E3}


def length(text: str) -> int:
    """Characters as a person counts them: combining marks, variation selectors, skin tones and the parts of a
    zero-width-joined emoji do not add to the count."""
    count, joined = 0, False
    for ch in text:
        cp = ord(ch)
        if cp == 0x200D:
            joined = True
            continue
        if cp in _JOINERS or unicodedata.combining(ch) or 0x1F3FB <= cp <= 0x1F3FF or 0xE0020 <= cp <= 0xE007F:
            continue
        if joined:
            joined = False
            continue
        count += 1
    return count


def norm(text: str) -> str:
    """Lowercase and full-width to half-width, so ＶＸ and vx match the same word."""
    return unicodedata.normalize("NFKC", text).lower()


def has(text: str, word: str) -> bool:
    return norm(word) in norm(text)


def first_index(text: str, word: str) -> int:
    """Where the word starts, counted in characters as `length` counts them; -1 if absent."""
    i = norm(text).find(norm(word))
    return -1 if i < 0 else length(norm(text)[:i])


def hits(text: str, words: list[str]) -> list[str]:
    """Rule words found in the text. A Latin word (vx, qq) must stand alone, so 'wxyz' does not match 'wx'."""
    t = norm(text)
    found = []
    for w in words:
        w = norm(w)
        if re.fullmatch(r"[a-z0-9]+", w):
            if re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", t):
                found.append(w)
        elif w in t:
            found.append(w)
    return found


def topics(text: str) -> list[str]:
    """#topics as Xiaohongshu and Douyin write them: '#穿搭' or '#穿搭[话题]#'."""
    return [m.rstrip("#") for m in re.findall(r"#([^\s#\[]+)(?:\[话题\])?#?", text)]


def note_tags(record: dict) -> list[str]:
    """Topics of a Xiaohongshu search result. Search answers often drop the '#' and leave the topics as
    space-separated words at the end of the description; when neither `hashtags` nor '#' is there, take those words."""
    if record.get("hashtags"):
        return list(record["hashtags"])
    desc = record.get("description") or ""
    if "#" in desc:
        return topics(desc)
    tail = re.split(r"[。！？!?~…，,；;]", desc)[-1]
    return [w for w in tail.split() if 2 <= len(w) <= 15 and not re.search(r"[^\w\u4e00-\u9fff]", w)]


def count(text: str, word: str) -> int:
    return norm(text).count(norm(word)) if word else 0


@dataclass
class Finding:
    level: str  # "fix": breaks a platform limit or rule; "improve": advice; "ok": passed
    rule: str
    message: str
    source: str = ""


def rule(platform: str, name: str) -> dict:
    return RULES[platform][name]


def report(title: str, findings: list[Finding], as_json: bool) -> int:
    """Print the findings; exit status 1 when any must be fixed, so a script or CI can gate on it."""
    if as_json:
        print(json.dumps({"check": title, "findings": [asdict(f) for f in findings]}, ensure_ascii=False, indent=2))
    else:
        print(title)
        mark = {"fix": "必须改", "improve": "建议改", "ok": "通过"}
        for f in sorted(findings, key=lambda f: ["fix", "improve", "ok"].index(f.level)):
            print(f"  [{mark[f.level]}] {f.message}")
        n = sum(f.level == "fix" for f in findings), sum(f.level == "improve" for f in findings)
        print(f"共 {n[0]} 处必须改、{n[1]} 处建议改。规则和出处见 rules.json。")
    return 1 if any(f.level == "fix" for f in findings) else 0


def word_checks(text: str, where: str, offsite: bool = True) -> list[Finding]:
    """Advertising-law words, medical claims and (on Xiaohongshu and Douyin) words that send people off-platform."""
    out = []
    groups = [("absolute_words", "广告法第九条禁用的绝对化用语"), ("medical_words", "广告法第十七条不许非医疗产品用的医疗用语")]
    if offsite:
        groups.append(("offsite_words", "导流到站外的词（会被限流或隐藏）"))
    for name, label in groups:
        r = rule("common", name)
        found = hits(text, r["words"])
        if found:
            out.append(Finding("fix", name, f"{where}有{label}：{'、'.join(found)}", r["source"]))
        else:
            out.append(Finding("ok", name, f"{where}没有{label}"))
    return out


def read_input(path: str | None) -> str:
    if path in (None, "-"):
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def split_draft(text: str) -> tuple[str, str]:
    """A draft file: the first non-empty line is the title, the rest is the body."""
    lines = text.strip().splitlines()
    return (lines[0].strip(), "\n".join(lines[1:]).strip()) if lines else ("", "")


# ---- live data ---------------------------------------------------------------------------------------------------

KEY_HELP = (
    "This step needs live data from Silkline Data (paid per record). Get a key at https://silklinedata.com/keys, then\n"
    "  export SILKLINE_API_KEY=slk_...\n"
    "Everything else in this repository works without a key."
)


class Silkline:
    """Calls the Silkline Data REST API. Each call is priced from the public catalog first; a call whose worst case
    would take the total past max_usd is refused before it is sent."""

    def __init__(self, max_usd: float, api: str | None = None, site: str | None = None, key: str | None = None):
        self.key = key if key is not None else os.environ.get("SILKLINE_API_KEY", "")
        if not self.key:
            sys.exit(KEY_HELP)
        self.api = (api or os.environ.get("SILKLINE_API_BASE", "https://api.silklinedata.com")).rstrip("/")
        self.site = (site or os.environ.get("SILKLINE_SITE", "https://silklinedata.com")).rstrip("/")
        self.max_usd, self.spent, self._catalog = max_usd, 0.0, None

    def _get(self, url: str, headers: dict | None = None) -> dict:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})}), timeout=60) as r:
            return json.load(r)

    def worst_cost(self, endpoint: str, limit: int) -> float:
        """The most `limit` records can cost: every record at the highest price, or the minimum for each source
        page they span, whichever is more (the public catalog's figures)."""
        if self._catalog is None:
            self._catalog = self._get(self.site + "/api/public-catalog")["data"]
        tool, mode = endpoint.split("/")
        for t in self._catalog["tools"]:
            for m in t["modes"] if t["tool"] == tool else []:
                if m["mode"] == mode:
                    per = max(float(e["price_usd"]) for e in m["events"])
                    pages = -(-limit // m["page_size"]) if m.get("page_size") else 1
                    return max(limit * per, pages * float(m["min_request_usd"]))
        sys.exit(f"Silkline Data has no endpoint {endpoint}")

    def call(self, endpoint: str, params: dict, limit: int) -> list[dict]:
        worst = self.worst_cost(endpoint, limit)
        if self.spent + worst > self.max_usd:
            raise Budget(f"{endpoint} could cost up to ${worst:.4f}; spent ${self.spent:.4f} of --max-usd {self.max_usd}")
        body = json.dumps({**params, "limit": limit}).encode()
        req = urllib.request.Request(f"{self.api}/v1/{endpoint}", data=body, method="POST", headers={
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json", "User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                answer = json.load(r)
        except urllib.error.HTTPError as e:
            err = json.loads(e.read() or b"{}").get("error", {})
            sys.exit(f"{endpoint}: {e.code} {err.get('code')}: {err.get('message')}")
        self.spent += float(answer.get("meta", {}).get("charged_usd", 0))
        return answer.get("data", [])


class Budget(Exception):
    """The next call could pass the spending cap."""


def median(values: list[float]) -> float:
    v = sorted(values)
    if not v:
        return 0.0
    mid = len(v) // 2
    return float(v[mid]) if len(v) % 2 else (v[mid - 1] + v[mid]) / 2
