"""The four checkers and the shared text helpers. Run: python3 -m unittest discover tests"""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin" / "scripts"))

import check_baidu  # noqa: E402
import check_douyin  # noqa: E402
import check_wechat  # noqa: E402
import check_xiaohongshu  # noqa: E402
import cnseo  # noqa: E402


def levels(findings, rule):
    return [f.level for f in findings if f.rule == rule]


class Text(unittest.TestCase):
    def test_length_counts_what_a_person_sees(self):
        self.assertEqual(cnseo.length("防晒霜"), 3)
        self.assertEqual(cnseo.length("4️⃣0️⃣套"), 3)  # keycap emoji are one each
        self.assertEqual(cnseo.length("👍🏽"), 1)  # skin tone joins the emoji
        self.assertEqual(cnseo.length("👨‍👩‍👧"), 1)  # zero-width-joined family
        self.assertEqual(cnseo.length("é"), 1)  # e plus combining accent

    def test_full_width_and_case_match(self):
        self.assertEqual(cnseo.hits("加我ＶＸ领取", ["vx"]), ["vx"])
        self.assertEqual(cnseo.hits("wxyz 型号", ["wx"]), [])  # Latin words must stand alone

    def test_topics(self):
        self.assertEqual(cnseo.topics("好用 #防晒霜[话题]# #夏天 #通勤"), ["防晒霜", "夏天", "通勤"])

    def test_note_tags_from_field_hash_or_description_tail(self):
        self.assertEqual(cnseo.note_tags({"hashtags": ["防晒"], "description": "x"}), ["防晒"])
        self.assertEqual(cnseo.note_tags({"description": "好用 #防晒霜 #夏天"}), ["防晒霜", "夏天"])
        self.assertEqual(cnseo.note_tags({"description": "防晒是关键。好用的防晒推荐 油皮防晒 防晒霜"}), ["好用的防晒推荐", "油皮防晒", "防晒霜"])

    def test_first_index_counts_visible_characters(self):
        self.assertEqual(cnseo.first_index("👍🏽防晒", "防晒"), 1)
        self.assertEqual(cnseo.first_index("无", "防晒"), -1)

    def test_every_rule_names_a_source(self):
        for platform, rules in cnseo.RULES.items():
            if platform.startswith("_"):
                continue
            for name, r in rules.items():
                self.assertTrue(r["source"].startswith("https://"), f"{platform}.{name}")
                self.assertIn(r["kind"], ("limit", "advice"), f"{platform}.{name}")


class Xiaohongshu(unittest.TestCase):
    GOOD_BODY = "防晒霜我试了三支，通勤用这支最清爽……\n#防晒霜 #通勤防晒 #夏天"

    def test_good_note_passes(self):
        f = check_xiaohongshu.check("通勤防晒霜实测", self.GOOD_BODY, "防晒霜")
        self.assertFalse([x for x in f if x.level == "fix"], f)
        self.assertEqual(levels(f, "keyword_in_title"), ["ok"])

    def test_title_over_twenty_must_be_fixed(self):
        f = check_xiaohongshu.check("这是一个非常非常非常非常非常非常长的标题啊", self.GOOD_BODY, "防晒霜")
        self.assertEqual(levels(f, "title_max"), ["fix"])

    def test_body_over_limit(self):
        f = check_xiaohongshu.check("标题", "字" * 1001)
        self.assertEqual(levels(f, "body_max"), ["fix"])

    def test_offsite_and_absolute_words(self):
        f = check_xiaohongshu.check("全网最好用的防晒", "想要的加vx #防晒霜 #夏天 #通勤")
        self.assertEqual(levels(f, "offsite_words"), ["fix"])
        self.assertEqual(levels(f, "absolute_words"), ["fix"])

    def test_keyword_late_and_missing_topic(self):
        body = "前面" * 60 + "防晒霜 #夏天 #通勤 #护肤"
        f = check_xiaohongshu.check("夏天出门", body, "防晒霜")
        self.assertEqual(levels(f, "keyword_in_title"), ["improve"])
        self.assertEqual(levels(f, "keyword_in_first"), ["improve"])
        self.assertEqual(levels(f, "keyword_topic"), ["improve"])

    def test_exit_status(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cnseo.report("t", check_xiaohongshu.check("全网最好", "x"), as_json=True), 1)


class Douyin(unittest.TestCase):
    def test_video_title_limit_and_image_title_limit(self):
        title = "粉" * 25
        self.assertEqual(levels(check_douyin.check(title, "#粉底液"), "title_max"), ["ok"])
        self.assertEqual(levels(check_douyin.check(title, "#粉底液", images=True), "title_max"), ["fix"])

    def test_keyword_in_first_sentence_of_voiceover(self):
        ok = check_douyin.check("粉底液怎么选", "#粉底液", "粉底液怎么选？今天一次讲清。", "粉底液")
        late = check_douyin.check("粉底液怎么选", "#粉底液", "大家好，我是小李，今天天气不错。我们来聊聊粉底液。", "粉底液")
        self.assertEqual(levels(ok, "hook"), ["ok"])
        self.assertEqual(levels(late, "hook"), ["improve"])

    def test_medical_claim(self):
        f = check_douyin.check("祛痘", "这款面霜能根治痘痘 #护肤", keyword="")
        self.assertEqual(levels(f, "medical_words"), ["fix"])


class Wechat(unittest.TestCase):
    def test_clickbait_and_digest(self):
        f = check_wechat.check("震惊！咖啡竟然这样喝", "咖啡……", digest="字" * 121, keyword="咖啡")
        self.assertEqual(levels(f, "clickbait"), ["fix"])
        self.assertEqual(levels(f, "digest_max"), ["fix"])

    def test_keyword_position_and_density(self):
        f = check_wechat.check("周末去哪里喝一杯好咖啡", "咖啡" * 20, digest="说说咖啡", keyword="咖啡")
        self.assertEqual(levels(f, "keyword_in_title"), ["ok"])
        self.assertEqual(levels(f, "density"), ["improve"])
        late = check_wechat.check("周末去城里哪个角落才能喝到一杯好咖啡", "x", keyword="咖啡")
        self.assertEqual(levels(late, "keyword_in_title"), ["improve"])

    def test_offsite_words_not_checked_on_wechat(self):
        f = check_wechat.check("咖啡指南", "关注公众号，加微信群", keyword="")
        self.assertEqual(levels(f, "offsite_words"), [])


class Baidu(unittest.TestCase):
    GOOD = """<html><head><title>家用咖啡机怎么选：五款实测对比</title>
    <meta name="description" content="我们在家用了三个月，比较五款家用咖啡机的出品、噪音、清洁和价格，给出不同预算的选择建议。">
    <meta name="viewport" content="width=device-width"><meta name="applicable-device" content="pc,mobile">
    <link rel="canonical" href="https://example.com/coffee"></head>
    <body><h1>家用咖啡机怎么选</h1><img src="a.jpg" alt="咖啡机"></body></html>"""

    def test_good_page(self):
        f = check_baidu.check(self.GOOD, "咖啡机", "https://example.com/coffee")
        self.assertEqual([x for x in f if x.level != "ok"], [])

    def test_problems(self):
        html = """<html><head><title>咖啡机-咖啡机-咖啡机价格-咖啡机</title><meta name="robots" content="noindex"></head>
        <body><h1>a</h1><h1>b</h1><img src="x"></body></html>"""
        f = check_baidu.check(html, "咖啡机", "http://example.com", robots_ok=False)
        for r in ("noindex", "robots_txt"):
            self.assertEqual(levels(f, r), ["fix"], r)
        for r in ("title_repeat", "description", "h1", "viewport", "canonical", "img_alt", "https"):
            self.assertEqual(levels(f, r), ["improve"], r)

    def test_long_title(self):
        f = check_baidu.check("<title>" + "长" * 40 + "</title>")
        self.assertEqual(levels(f, "title_max"), ["improve"])


if __name__ == "__main__":
    unittest.main()
