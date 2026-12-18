"""ทดสอบแบบไม่ต่ออินเทอร์เน็ต: python -m unittest discover -s qc_tool/tests -t ."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import anthropic

from qc_tool import analyze, fanqie, market, report, sample

TXT = """书籍信息

书名：测试小说
作者：某人
连载状态：已完结
字数：100.2 万字
阅读量：6517

【简介】
【年代+萌宝+团宠】
一个简介。

————————————————————————————————

第1章 开始

章节更新时间：2026-12-15 19:00

第一章的内容。
第二段。

""" + "".join(f"第{i}章 标题{i}\n\n章节更新时间：2026-12-16 19:00\n\n内容{i}。\n\n" for i in range(2, 201))


class TestSample(unittest.TestCase):
    def test_from_text(self):
        nv = sample.from_text(TXT, "x.txt")
        self.assertEqual(nv.title, "测试小说")
        self.assertEqual(nv.read_count, 6517)
        self.assertEqual(nv.word_count, 1002000)
        self.assertTrue(nv.finished)
        self.assertEqual(nv.tags, ["年代", "萌宝", "团宠"])
        self.assertEqual(len(nv.titles), 200)
        self.assertEqual(nv.texts[0], "第一章的内容。\n第二段。")
        st = sample.stats(nv)
        self.assertTrue(st["bulk_upload"])  # 200 ตอนลงใน 2 วัน
        ex = sample.build_excerpt(nv)
        self.assertIn("ตอนที่ 1: 第1章 开始 [เต็มตอน]", ex)
        self.assertIn("ตอนสุดท้าย", ex)

    def test_sample_orders(self):
        self.assertEqual(sample.sample_orders(2), [0, 1])
        o = sample.sample_orders(500)
        self.assertEqual(o[:3], [0, 1, 2])
        self.assertEqual(o[-1], 499)
        self.assertEqual(len(o), len(set(o)))

    def test_no_chapters(self):
        with self.assertRaises(ValueError):
            sample.from_text("ไม่มีหัวตอน", "x.txt")


class TestFanqie(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(fanqie.decode("\ue3e9家")[0], "在家")
        text, unknown = fanqie.decode("\ue55a")
        self.assertIn(text, ("□", fanqie.FONT_MAP.get("\ue55a", "□")))

    def test_book_id(self):
        self.assertEqual(fanqie.extract_book_id("https://fanqienovel.com/page/7624469403525975064?x=1"),
                         "7624469403525975064")
        with self.assertRaises(ValueError):
            fanqie.extract_book_id("https://example.com/")


class TestMarket(unittest.TestCase):
    def test_embedded(self):
        obj = {"bookName": "เรื่อง A", "category": "novel", "bookTypes": ["transmigration"],
               "bookTags": ["#ยุค 70"], "bookViews": 10, "bookId": "a", "totalChapters": 300}
        html = "x" + json.dumps(obj, ensure_ascii=False).replace('"', '\\"') + "y" * 3
        items = market._embedded_books(html + html)
        self.assertEqual(len(items), 1)
        snap = market.Snapshot("My Novel", [market.Book("My Novel", "b", 1, "เรื่อง A",
                                                        ["ทะลุมิติ"], ["ยุค70"], 10, 300)], [], 0)
        s = market.summarize([snap, market.Snapshot("Enjoy Book", [], ["ล่ม"], 0)])
        self.assertIn("ทะลุมิติ(1)", s)
        self.assertIn("Enjoy Book: ดึงข้อมูลไม่ได้", s)


REPORT = {
    "overall_score": 7.5, "verdict": "แนะนำให้ลงก่อน", "one_line": "ดี", "synopsis_th": "พล็อต",
    "genres_th": ["ย้อนยุค"], "hook": {"score": 8, "comment": "แรง"},
    "writing_quality": {"score": 7, "comment": "ดี"}, "strengths": ["a"],
    "flat_points": [{"where": "ช่วงตอน 200–400", "issue": "แผ่ว", "severity": "กลาง"}],
    "risks": ["b"], "market_fit": [{"site": "My Novel", "score": 8, "reason": "ตรง",
                                     "similar_ranked_titles": ["เรื่อง A"]}],
    "recommendations": ["c"], "thai_title_ideas": ["ชื่อ"], "limitations": "ตัวอย่าง",
}


class _Fake(BaseHTTPRequestHandler):
    seen = {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        _Fake.seen = {"body": body, "path": self.path, "beta": self.headers.get("anthropic-beta")}
        out = json.dumps({
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": json.dumps(REPORT, ensure_ascii=False)}],
            "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 30000, "output_tokens": 3000},
        }).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


class TestAnalyze(unittest.TestCase):
    def test_request_and_parse(self):
        srv = HTTPServer(("127.0.0.1", 0), _Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            client = anthropic.Anthropic(api_key="test", base_url=f"http://127.0.0.1:{srv.server_port}")
            rep, usage = analyze.analyze("ตัวอย่าง", "ตลาด", ["My Novel"], client=client)
        finally:
            srv.shutdown()
            srv.server_close()
        body = _Fake.seen["body"]
        self.assertEqual(body["model"], "claude-opus-5-5")
        self.assertEqual(body["fallbacks"], "default")
        self.assertEqual(body["output_config"]["format"]["type"], "json_schema")
        self.assertIn("server-side-fallback-2026-07-01", _Fake.seen["beta"])
        self.assertEqual(rep["overall_score"], 7.5)
        self.assertAlmostEqual(analyze.estimate_cost_usd(usage), 0.18)
        md = report.to_markdown("เรื่อง", rep)
        self.assertIn("**คะแนนรวม 7.5/10 — แนะนำให้ลงก่อน**", md)
        self.assertIn("ช่วงตอน 200–400", md)


if __name__ == "__main__":
    unittest.main()
