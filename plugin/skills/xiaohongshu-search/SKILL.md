---
name: xiaohongshu-search
description: "Get a Xiaohongshu (RedNote, 小红书) note found in Xiaohongshu search and keep it from being held back: check a draft's title, body, topics and risky words, find which words people search with a keyword and how hot they are, and study the notes that already rank. Use when writing, reviewing or planning 小红书 notes, 种草 content, or keyword research for Xiaohongshu."
---

# Xiaohongshu search (小红书搜索)

Scripts live in `plugin/scripts/`, two folders above this file; the commands below are run from `plugin/` (or give the full path). Run them with `python3`; they need only the standard library. The ones marked *free* need no key and send nothing anywhere.

## 1. Write a note search can find (free)

Xiaohongshu search matches the title, the body and the #topics. Before posting, run:

```bash
python3 scripts/check_xiaohongshu.py draft.txt --keyword 防晒霜
```

`draft.txt` has the title on its first line and the body (with #topics) after it. It reports, with the source of each rule in `scripts/rules.json`:

- title at most 20 characters (emoji and punctuation count); about 15 shows in full in the feed
- body at most 1,000 characters, topics included
- the search word in the title, in the first 100 characters of the body, and as a topic spelled exactly the same
- 3 to 10 topics
- words that get a note held back: Advertising Law absolute words (最好, 第一, 全网最…), medical claims for non-medicine (根治, 消炎…), and anything that sends people off the platform (微信, vx, 二维码, 淘宝, 私信我…)

Exit status 1 means something must be fixed. Fix those first, then the advice. When you rewrite, keep the writer's voice: change the words that matter for search, not the whole note.

## 2. Find the words people search (live data)

```bash
python3 scripts/keywords.py xiaohongshu 防晒霜 --max-usd 0.10
```

Reads the top 20 notes for the word and lists the topics they carry, with how many notes and how many likes carry each: the words that travel with the seed. Good topics to add are the ones on several high-like notes. For words people type into a search box, Baidu's suggestions are free and close: `python3 scripts/baidu_suggest.py 防晒霜 --expand`.

## 3. Study the notes that already rank (live data)

```bash
python3 scripts/competitors.py xiaohongshu 防晒霜 --limit 20 --max-usd 0.10 --csv top.csv
```

Reports the title length the ranking notes use, how many put the word in the title, their common topics, the median engagement (likes + saves + comments + shares) and the ten with the most, with links. Use it to pick an angle the top notes do not cover, not to copy them.

## Live data and cost

Steps 2 and 3 use Silkline Data's API (paid per record, the key in `SILKLINE_API_KEY`; get one at https://silklinedata.com/keys). Each call is priced from the public catalog first, and none is sent that could take the total past `--max-usd`; the cost is printed at the end. Twenty Xiaohongshu search results cost about $0.02. If there is no key, the script says so and stops: do steps 1 and the free Baidu suggestions, and tell the person where to get a key.

## What not to promise

These checks remove reasons a note is held back or missed; they do not guarantee ranking or traffic. Platform limits change: when a check and the app disagree, trust the app.
