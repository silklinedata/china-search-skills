---
name: douyin-search
description: "Get a Douyin (抖音) video or image post found in Douyin search: check the title, description, #topics, voice-over script and risky words, measure how hot a keyword and its hashtags are, and study the videos that already rank. Use when writing, reviewing or planning 抖音 videos or image posts, scripts, hashtags, or keyword research for Douyin."
---

# Douyin search (抖音搜索)

Scripts live in `plugin/scripts/`, two folders above this file; the commands below are run from `plugin/` (or give the full path). Standard-library Python only.

## 1. Write a post search can find (free)

Douyin search reads the title, the description, the #topics, and what is said and shown in the video. Check a post before publishing:

```bash
python3 scripts/check_douyin.py --title "粉底液怎么选" --description "@desc.txt" --script voiceover.txt --keyword 粉底液
# image post: add --images (title limit 20 instead of 30)
```

It reports, with sources in `scripts/rules.json`:

- title at most 30 characters for a video, 20 for an image post
- description at most 1,000 characters, topics included; 3 to 5 topics, one spelled exactly like the search word
- the search word in the title, the description, and the first sentence of the voice-over (about the first 3 seconds): search reads speech and subtitles, and the opening decides whether people stay
- Advertising Law absolute words, medical claims, and words that send people off the platform

Exit status 1 means something must be fixed.

## 2. How hot is the keyword (live data)

```bash
python3 scripts/keywords.py douyin 露营 --max-usd 0.10
```

Lists hashtags matching the word with their total views and how many people posted under each, and any entry on the hot-search board containing it. A hashtag with many views but few creators is room to rank; one with huge numbers on both is crowded. Free alternative for what people type: `python3 scripts/baidu_suggest.py 露营 --expand`.

## 3. Study the videos that already rank (live data)

```bash
python3 scripts/competitors.py douyin 粉底液 --limit 10 --max-usd 0.15 --csv top.csv
```

Title length, how many put the word in the title, common hashtags, median engagement and the ten with the most (with duration and link). Watch the top three's first three seconds before writing your opening.

## Live data and cost

Steps 2 and 3 use Silkline Data's API (`SILKLINE_API_KEY`, https://silklinedata.com/keys); nothing is sent that could pass `--max-usd`, and the cost is printed. Ten Douyin search results cost at most $0.05; the hashtag lookup with the hot board at most $0.05. Without a key, do step 1 and the Baidu suggestions, and say where to get a key.

## What not to promise

The checks remove reasons a post is missed or limited; they do not promise views. When the app shows a different limit, trust the app.
