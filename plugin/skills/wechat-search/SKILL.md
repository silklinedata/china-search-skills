---
name: wechat-search
description: "Get a WeChat Official Account (公众号) article found in WeChat Search (微信搜一搜): check the title, digest and body for search and for clickbait, read the WeChat Index for a keyword and its autocomplete, and study the articles that already rank. Use when writing or reviewing 公众号 articles, titles and digests, or doing keyword research for WeChat."
---

# WeChat Search (微信搜一搜)

Scripts live in `plugin/scripts/`, two folders above this file; the commands below are run from `plugin/` (or give the full path). Standard-library Python only.

## 1. Write an article search can find (free)

WeChat Search matches the account's name and introduction, the article title, the digest (摘要) and the body. WeChat treats clickbait titles as cheating. Check an article before publishing:

```bash
python3 scripts/check_wechat.py article.txt --digest "一句话说清这篇讲什么" --keyword 咖啡
```

`article.txt` has the title on the first line and the body after. It reports, with sources in `scripts/rules.json`:

- title at most 64 characters; search results cut it after about 26, so the point goes first
- the search word in the first 12 characters of the title and in the first 100 of the body
- a digest of at most 120 characters that contains the search word (without one, WeChat takes the opening of the body)
- the word at more than 5 percent of the body reads as stuffing
- clickbait words (震惊, 速看, 转疯了…), Advertising Law absolute words and medical claims

Also check the account itself: its name and introduction are matched too, so the main topic word belongs in the introduction.

## 2. How hot is the keyword (live data)

```bash
python3 scripts/keywords.py wechat 露营 --max-usd 0.60
python3 scripts/keywords.py wechat 露营 --trends 2 --max-usd 1.10   # also chart two suggestions
```

Prints WeChat Index autocomplete for the word (what people type in WeChat) and the 30-day WeChat Index for it: latest, average and peak with its date. WeChat Index is the costliest lookup here, $0.25 a word, so chart the seed first and add suggestions only when the choice between them matters. Free alternative: `python3 scripts/baidu_suggest.py 露营 --expand`.

## 3. Study the articles that already rank (live data)

```bash
python3 scripts/competitors.py wechat 咖啡 --limit 20 --max-usd 0.10 --csv top.csv
```

Title length, how many put the word in the title, median reads and the ten most read, with account names and links.

## Live data and cost

Steps 2 and 3 use Silkline Data's API (`SILKLINE_API_KEY`, https://silklinedata.com/keys); nothing is sent that could pass `--max-usd`, and the cost is printed. Without a key, do step 1 and the Baidu suggestions, and say where to get a key.

## What not to promise

The checks remove reasons an article is missed or demoted; they do not promise ranking. Ranking also depends on the account's age, history and readers, which no draft check can see.
