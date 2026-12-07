"""The live-data scripts against a fake Silkline on localhost: pricing, the spending cap, and the reports.
Run: python3 -m unittest discover tests"""
import io
import json
import sys
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin" / "scripts"))

import baidu_suggest  # noqa: E402
import cnseo  # noqa: E402
import competitors  # noqa: E402
import keywords  # noqa: E402

CATALOG = {"data": {"tools": [
    {"tool": "xiaohongshu", "modes": [{"mode": "search", "page_size": 20, "min_request_usd": "0.015", "events": [{"price_usd": "0.0012"}]}]},
    {"tool": "douyin", "modes": [
        {"mode": "hashtagSearch", "page_size": 13, "min_request_usd": "0.015", "events": [{"price_usd": "0.002"}]},
        {"mode": "hot", "page_size": 10, "min_request_usd": "0.0015", "events": [{"price_usd": "0.00025"}]},
        {"mode": "search", "page_size": 10, "min_request_usd": "0.03", "events": [{"price_usd": "0.005"}]}]},
    {"tool": "wechat-index", "modes": [
        {"mode": "suggestions", "page_size": 1, "min_request_usd": "0.15", "events": [{"price_usd": "0.25"}]},
        {"mode": "trend", "page_size": 1, "min_request_usd": "0.15", "events": [{"price_usd": "0.25"}]}]},
    {"tool": "wechat", "modes": [{"mode": "search", "page_size": 20, "min_request_usd": "0.015", "events": [{"price_usd": "0.0012"}]}]},
]}}

DATA = {
    "xiaohongshu/search": [
        {"title": "通勤防晒霜实测", "description": "#防晒霜 #通勤", "likes": 100, "collects": 50, "comments": 5, "shares": 1, "url": "u1"},
        {"title": "夏天必备", "description": "防晒霜 夏天", "hashtags": ["防晒霜", "夏天"], "likes": 900, "collects": 10, "comments": 0, "shares": 0, "url": "u2"}],
    "douyin/hashtagSearch": [{"word": "露营", "viewCount": 1000, "userCount": 10}],
    "douyin/hot": [{"rank": 3, "word": "露营装备推荐", "hotValue": 5}, {"rank": 4, "word": "别的", "hotValue": 1}],
    "douyin/search": [{"description": "粉底液怎么选 #粉底液 #彩妆", "hashtags": ["粉底液", "彩妆"], "likeCount": 10, "collectCount": 1,
                       "commentCount": 1, "shareCount": 1, "durationSeconds": 30.2, "url": "d1"}],
    "wechat-index/suggestions": [{"keyword": "露营", "suggestions": ["露营", "露营装备", "露营地"]}],
    "wechat-index/trend": [{"keyword": "露营", "latestIndex": 10, "averageIndex": 8, "peakIndex": 20, "peakDate": "2026-11-20"}],
    "wechat/search": [{"title": "咖啡怎么喝", "readCount": 1000, "accountName": "某号", "url": "w1"}],
}


class Fake(BaseHTTPRequestHandler):
    calls = []

    def log_message(self, *a):
        pass

    def _send(self, code, body):
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self._send(200, CATALOG)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        endpoint = self.path.removeprefix("/v1/")
        Fake.calls.append((endpoint, body, self.headers["Authorization"]))
        if self.headers["Authorization"] != "Bearer slk_test":
            return self._send(401, {"error": {"code": "invalid_key", "message": "bad key"}})
        rows = DATA[endpoint][: body["limit"]]
        tool, mode = endpoint.split("/")
        price = next(float(m["events"][0]["price_usd"]) for t in CATALOG["data"]["tools"] if t["tool"] == tool for m in t["modes"] if m["mode"] == mode)
        self._send(200, {"data": rows, "meta": {"charged_usd": f"{price * len(rows):.6f}"}})


class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.env = mock.patch.dict("os.environ", {"SILKLINE_API_BASE": base, "SILKLINE_SITE": base, "SILKLINE_API_KEY": "slk_test"})
        cls.env.start()

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.server.shutdown()

    def setUp(self):
        Fake.calls.clear()

    def run_main(self, module, *argv):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["x", *argv]), redirect_stdout(out):
            code = module.main()
        return code, out.getvalue()

    def test_no_key_says_where_to_get_one(self):
        with mock.patch.dict("os.environ", {"SILKLINE_API_KEY": ""}):
            with self.assertRaises(SystemExit) as e:
                cnseo.Silkline(1.0)
        self.assertIn("silklinedata.com/keys", str(e.exception.code))

    def test_worst_cost_is_records_or_page_minimums(self):
        api = cnseo.Silkline(1.0)
        self.assertAlmostEqual(api.worst_cost("douyin/search", 20), 0.1)  # 20 x 0.005 beats 2 pages x 0.03
        self.assertAlmostEqual(api.worst_cost("xiaohongshu/search", 5), 0.015)  # one page minimum beats 5 x 0.0012

    def test_cap_refuses_before_sending(self):
        api = cnseo.Silkline(0.2)
        with self.assertRaises(cnseo.Budget):
            api.call("wechat-index/trend", {"keywords": ["x"]}, 1)
            api.call("wechat-index/trend", {"keywords": ["x"]}, 1)
        self.assertEqual(len(Fake.calls), 0)  # 0.25 worst case > 0.2: nothing sent

    def test_spent_comes_from_the_answer(self):
        api = cnseo.Silkline(1.0)
        api.call("xiaohongshu/search", {"keyword": "防晒霜"}, 2)
        self.assertAlmostEqual(api.spent, 0.0024)
        self.assertEqual(Fake.calls[0][1], {"keyword": "防晒霜", "limit": 2})

    def test_wrong_key_exits_with_the_error(self):
        api = cnseo.Silkline(1.0, key="slk_wrong")
        with self.assertRaises(SystemExit) as e:
            api.call("xiaohongshu/search", {"keyword": "x"}, 1)
        self.assertIn("invalid_key", str(e.exception.code))

    def test_keywords_xiaohongshu_weights_topics_by_likes(self):
        code, out = self.run_main(keywords, "xiaohongshu", "防晒霜", "--json")
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(data["related_topics"][0], {"topic": "防晒霜", "notes": 2, "likes": 1000})

    def test_keywords_douyin_filters_hot_board(self):
        _, out = self.run_main(keywords, "douyin", "露营", "--json")
        data = json.loads(out)
        self.assertEqual([h["word"] for h in data["hot_search"]], ["露营装备推荐"])
        self.assertEqual(data["hashtags"][0]["views"], 1000)

    def test_keywords_wechat_stops_at_cap(self):
        _, out = self.run_main(keywords, "wechat", "露营", "--trends", "2", "--max-usd", "0.6", "--json")
        data = json.loads(out)
        self.assertEqual(len(data["trend"]), 1)  # suggestions 0.25 + one trend 0.25; the next would pass 0.6
        self.assertIn("trend_skipped", data)

    def test_competitors_summary_and_csv(self):
        path = Path(self.id().replace(".", "_") + ".csv")
        try:
            _, out = self.run_main(competitors, "xiaohongshu", "防晒霜", "--json", "--csv", str(path))
            s = json.loads(out)
            self.assertEqual(s["keyword_in_title_share"], 0.5)
            self.assertEqual(s["top"][0]["url"], "u2")  # 910 engagement beats 156
            self.assertEqual(s["top_topics"][0], ["防晒霜", 2])
            text = path.read_text(encoding="utf-8-sig")
            self.assertIn("防晒霜 通勤", text)
        finally:
            path.unlink(missing_ok=True)

    def test_competitors_douyin_title_and_wechat_reads(self):
        _, out = self.run_main(competitors, "douyin", "粉底液", "--json")
        self.assertEqual(json.loads(out)["top"][0]["title"], "粉底液怎么选")
        _, out = self.run_main(competitors, "wechat", "咖啡", "--json")
        self.assertEqual(json.loads(out)["engagement_median"], 1000)


class BaiduSuggest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(baidu_suggest.parse({"g": [{"q": "咖啡机推荐"}, {"q": ""}, {}]}), ["咖啡机推荐"])
        self.assertEqual(baidu_suggest.parse({"q": "x"}), [])

    def test_expand_asks_each_question_word_and_survives_a_failure(self):
        asked = []

        def ask(q):
            asked.append(q)
            if q.endswith("多少钱"):
                raise OSError("timeout")
            return [q + "1"]

        got = baidu_suggest.collect("咖啡机", True, ask=ask, pause=0)
        self.assertEqual(len(asked), 1 + len(baidu_suggest.EXPAND))
        self.assertEqual(got["咖啡机多少钱"], [])
        self.assertEqual(got["咖啡机"], ["咖啡机1"])


if __name__ == "__main__":
    unittest.main()
