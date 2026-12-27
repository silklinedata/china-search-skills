# 中文搜索 Skills

**让内容在中文搜索里被找到。** 给 Claude Code、Codex 和任何 AI 助手用的一组 skill：小红书笔记、抖音作品、公众号文章、网页，发出去之前先按各平台搜索的规矩查一遍；再查人们真在搜什么词、排在前面的内容长什么样。

[English](README.md)

小红书、抖音、微信搜一搜、百度各有各的字数上限、禁用词和「好标题」的标准。小红书标题 26 个字放不下，「全网最好」碰广告法，笔记里一句「加 vx」就会被搜索隐藏。这些在发之前就能查出来。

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

## 安装

| 客户端 | 怎么装 |
|---|---|
| Claude Code | `claude plugin marketplace add silklinedata/china-search-skills`，再 `claude plugin install china-search@china-search` |
| Codex | `codex plugin marketplace add silklinedata/china-search-skills`，再 `codex plugin add china-search@china-search` |
| 别的 AI 助手，或自己手动跑 | 克隆仓库。skill 是 [`plugin/skills/`](plugin/skills/) 里的 Markdown，脚本是 [`plugin/scripts/`](plugin/scripts/) 里的 Python |

Python 3.9 以上，只用标准库，不用 `pip install` 任何东西。

## 有什么

| 平台 | 写得能被搜到（免费） | 人们搜什么（免费或实时） | 谁排在前面（实时） |
|---|---|---|---|
| 小红书 | `check_xiaohongshu.py`：标题、正文、话题、违禁词和导流词 | `keywords.py xiaohongshu`：热门笔记里和这个词一起出现的话题，按点赞加权 | `competitors.py xiaohongshu` |
| 抖音 | `check_douyin.py`：标题、描述、话题、口播开头几秒有没有说到搜索词 | `keywords.py douyin`：相关话题的播放量和参与人数、热搜榜命中 | `competitors.py douyin` |
| 微信搜一搜 | `check_wechat.py`：标题、摘要、关键词位置和密度、标题党 | `keywords.py wechat`：微信指数联想词和 30 天指数 | `competitors.py wechat` |
| 百度 | `check_baidu.py`：一个网址或 HTML 文件，连 robots.txt 和 noindex 一起查 | `baidu_suggest.py`：百度联想词，加上疑问词扩展，**免费** | 自己看搜索结果页 |

每个平台在 [`plugin/skills/`](plugin/skills/) 里有一个 skill，告诉 AI 什么时候跑哪个脚本、结果怎么读。直接用大白话问就行：「帮我查一下这篇小红书草稿，关键词防晒霜」「百度上搜咖啡机的人还会搜什么」「抖音露营排前面的视频有什么共同点」。

## 每条规则都有出处

字数上限和词表都在 [`plugin/scripts/rules.json`](plugin/scripts/rules.json) 一个文件里。每条写明是平台的**硬上限**（输入框或展示在这里截断），还是从业者的**建议**，并附出处：中国政府网上的广告法原文、小红书关于站外交易的规则、各平台搜索的指南。检查结果先列必须改的、再列建议改的；有必须改的就以状态码 1 退出，能直接放进脚本或 CI。

平台会不打招呼改上限。检查结果和 App 里看到的不一样时，以 App 为准，欢迎提 issue。

## 实时数据（可选）

检查和百度联想词免费、离线可用（百度那两个脚本会向百度发几次请求）。小红书、抖音、微信的关键词热度和对手分析要实时数据，脚本从 [Silkline Data](https://silklinedata.com) 取，按条付费：

```bash
export SILKLINE_API_KEY=slk_...        # 在 https://silklinedata.com/keys 拿
python3 plugin/scripts/competitors.py xiaohongshu 防晒霜 --limit 20 --max-usd 0.10
```

每次调用发出前先按公开价目算好最多花多少，可能让总花费超过 `--max-usd` 的调用不发，结束时打印花了多少。小红书 20 条结果约 0.02 美元。没有 key 时脚本会说去哪拿并停下，其他功能照常能用。

## 测试

```bash
python3 -m unittest discover tests
```

检查脚本用合格和不合格的草稿测；实时数据脚本对着本机上的假接口测：算价、花费上限、key 不对、报告内容。

## 不做什么

不发帖、不评论、不登录、不自动操作任何账号。不承诺排名和流量：只把内容被漏掉、被限流的原因找出来，再给你看排在前面的人做对了什么。

## 许可

MIT。由 [Silkline Data](https://silklinedata.com) 制作。
