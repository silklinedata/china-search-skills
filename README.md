# China Search Skills

**Get found in Chinese search.** Skills for Claude Code, Codex and any AI agent that check a Xiaohongshu note, a Douyin post, a WeChat article or a web page against what each platform's search wants, before it goes out. Then they find what people actually search for and show what already ranks.

[中文说明](README.zh-CN.md)

Google is not available in mainland China. People search inside Xiaohongshu (RedNote), Douyin, WeChat and Baidu, and each of these has its own limits, its own banned words and its own idea of a good title. A 26-character Xiaohongshu title does not fit. 全网最好 can break the Advertising Law. A note that mentions vx gets hidden from search. These skills catch that before you post.

```text
$ python3 check_xiaohongshu.py draft.txt --keyword 防晒霜
小红书笔记体检
  [必须改] 标题 26 字，超过 20 字的上限（emoji 和标点都算）
  [必须改] 标题或正文有广告法第九条禁用的绝对化用语：最好、全网最
  [必须改] 标题或正文有导流到站外的词（会被限流或隐藏）：vx、加v
  [建议改] 正文里没有「防晒霜」，前 100 字里再说一次
  [建议改] 话题里没有 #防晒霜：加一个和搜索词一字不差的话题
  [建议改] 只有 2 个话题，加到 3 到 5 个人们真会搜的词
  …
共 3 处必须改、3 处建议改。规则和出处见 rules.json。
```

## Install

| Client | How |
|---|---|
| Claude Code | `claude plugin marketplace add silklinedata/china-search-skills`, then `claude plugin install china-search@china-search` |
| Codex | `codex plugin marketplace add silklinedata/china-search-skills`, then `codex plugin add china-search@china-search` |
| Any other agent, or by hand | Clone the repository. The skills are plain Markdown in [`plugin/skills/`](plugin/skills/) and the scripts are plain Python in [`plugin/scripts/`](plugin/scripts/) |

Python 3.9 or newer, standard library only. Nothing to `pip install`.

## What is in it

| Platform | Write so search finds it (free) | What people search (free or live) | What already ranks (live) |
|---|---|---|---|
| Xiaohongshu 小红书 | `check_xiaohongshu.py`: title, body, topics, banned and off-platform words | `keywords.py xiaohongshu`: topics that travel with the word on top notes, weighted by likes | `competitors.py xiaohongshu` |
| Douyin 抖音 | `check_douyin.py`: title, description, topics, keyword in the first seconds of the voice-over | `keywords.py douyin`: matching hashtags with views and creator counts, hot-search hits | `competitors.py douyin` |
| WeChat 搜一搜 | `check_wechat.py`: title, digest, keyword position and density, clickbait | `keywords.py wechat`: WeChat Index autocomplete and 30-day index | `competitors.py wechat` |
| Baidu 百度 | `check_baidu.py`: a URL or HTML file, including robots.txt and noindex | `baidu_suggest.py`: Baidu autocomplete widened with question words, **free** | read the results page yourself |

Each platform has a skill in [`plugin/skills/`](plugin/skills/) that tells the agent when to run which script and how to read the result. Ask in plain words: *"Check my Xiaohongshu draft for 防晒霜"*, *"What do people search on Baidu after 咖啡机?"*, *"What do the top Douyin videos for 露营 have in common?"*

## Every rule has a source

The limits and word lists live in one file, [`plugin/scripts/rules.json`](plugin/scripts/rules.json). Each rule says whether it is a platform **limit** (the input box or the display cuts there) or practitioners' **advice**, and links to where it comes from: the Advertising Law on gov.cn, Xiaohongshu's rules on off-platform trading, guides on each platform's search. The checks print fixes first and advice second, and exit with status 1 when something must be fixed, so they work in a script or CI.

Platforms change their limits without notice. When a check disagrees with what the app shows, trust the app and open an issue.

## Live data, optional

The checks and Baidu suggestions are free and run offline (the Baidu scripts make a few requests to Baidu). Keyword heat and competitor research on Xiaohongshu, Douyin and WeChat need live data. These scripts get it from [Silkline Data](https://silklinedata.com), which is paid per record:

```bash
export SILKLINE_API_KEY=slk_...        # from https://silklinedata.com/keys
python3 plugin/scripts/competitors.py xiaohongshu 防晒霜 --limit 20 --max-usd 0.10
```

Every call is priced from the public catalog before it is sent. A call that could take the total past `--max-usd` is not sent, and the cost is printed at the end. Twenty Xiaohongshu results cost about $0.02. Without a key, the script says where to get one and stops; everything else keeps working.

```text
$ python3 keywords.py douyin 露营
douyin 关键词：露营
  话题（播放量、参与人数）：
    #露营  74,617,819,109 播放  5,420,774 人参与
    #露营装备  8,434,015,062 播放  991,264 人参与
    #露营美食  6,576,929,218 播放  713,353 人参与
    #野外露营  5,459,505,814 播放  318,979 人参与
    #露营帐篷  3,409,062,610 播放  757,175 人参与
  …
花费 $0.0325
```

## Tests

```bash
python3 -m unittest discover tests
```

The checkers are tested on good and bad drafts. The live scripts are tested against a fake API on localhost: pricing, the spending cap, a wrong key, the reports.

## What these skills do not do

They do not post, comment, log in or automate any account. They do not promise ranking or traffic: they remove the reasons content is missed or held back, and show you what the winners do.

## License

MIT. Made by [Silkline Data](https://silklinedata.com).
