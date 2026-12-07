---
name: baidu-search
description: "Get a web page found in Baidu (百度): check a live URL or an HTML file for title, description, H1, mobile signals, canonical, noindex and whether robots.txt lets Baiduspider in, and find what people type into Baidu after a keyword, free. Use when reviewing a Chinese website or page for Baidu SEO, or doing free Chinese keyword research."
---

# Baidu search (百度搜索)

Scripts live in `plugin/scripts/`, two folders above this file; the commands below are run from `plugin/` (or give the full path). Everything in this skill is free and needs no key.

## 1. Check a page

```bash
python3 scripts/check_baidu.py https://example.com/page --keyword 咖啡机
python3 scripts/check_baidu.py saved-page.html --keyword 咖啡机
```

For a URL it reads the page and the site's robots.txt (two requests). It reports, with sources in `scripts/rules.json`:

- must fix: `noindex` on the page, robots.txt shutting out Baiduspider, no `<title>`
- title: Baidu shows about 30 Chinese characters (25 is safe, phones show less); not too short; no repeated words (stuffing)
- meta description: about 50 characters is what Baidu's page quality guide asks for; past about 110 it is cut
- the keyword in the title, the description and the H1; exactly one H1
- mobile: a viewport, and `<meta name="applicable-device" content="pc,mobile">` on a responsive page
- canonical, image alt text, https
- Advertising Law absolute words and medical claims in the page text

Exit status 1 means something must be fixed. Check the five or ten pages that matter most rather than the whole site.

## 2. What people type into Baidu

```bash
python3 scripts/baidu_suggest.py 咖啡机 --expand
```

Asks Baidu's own autocomplete for the word, and with `--expand` for the word followed by 怎么, 哪个好, 推荐, 多少钱, 排行, 和, 是什么 and 教程 (nine requests, one a second), then merges them: long-tail searches to write pages for. The same list is a free stand-in for keyword research on Xiaohongshu, Douyin and WeChat.

## 3. Study who ranks

Open `https://www.baidu.com/s?wd=<keyword>` and read the first page yourself; a script that scrapes Baidu results would be blocked and is not included. Note which results are Baidu's own products (百家号, 知道, 百科): for many queries a 百家号 article or a 知道 answer is the realistic way onto the first page.

## What not to promise

These checks remove reasons a page is missed; they do not promise ranking or traffic. A site hosted in mainland China also needs an ICP filing by law, which no page check can see.
