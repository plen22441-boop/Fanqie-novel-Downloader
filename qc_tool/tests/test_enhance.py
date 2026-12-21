"""ทดสอบชุดคำสั่งเสริมแต่งแบบไม่ต่ออินเทอร์เน็ต: python -m unittest discover -s qc_tool/tests -t ."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import anthropic

from qc_tool import enhance, sample


def _chapter(i: int) -> str:
    if i <= 40:  # ช่วงต้น: บทพูดเยอะ ปิดท้ายด้วยคำพูด
        body = "唐念念笑道：“你算什么东西？”\n" * 20 + "“草！”"
    else:        # ช่วงหลัง: บรรยายยาว ปิดท้ายเรียบ
        body = "工厂里的机器轰隆隆地转着，工人们都在认真干活，日子一天天过去了。\n" * 20
    if i == 50:
        body += "\n求月票，感谢宝子们的打赏！"
    if i == 60:
        body += "\n他被凌迟处死。"
    return f"第{i}章 标题{i}\n\n章节更新时间：2026-12-16 19:00\n\n{body}\n\n"


TXT = "书籍信息\n\n书名：测试小说\n作者：某人\n\n【简介】\n简介。\n\n" + "".join(_chapter(i) for i in range(1, 201))

DATA = {
    "thai_title_ideas": ["ชื่อหนึ่ง"], "story_core_th": "นางเอกแรง",
    "glossary": [{"source": "唐念念", "thai": "ถังเนี่ยนเนี่ยน", "kind": "ตัวละคร", "note": "นางเอก"}],
    "voices": [{"character": "ถังเนี่ยนเนี่ยน", "self_pronoun": "ฉัน", "address_others": "แก",
                "tone": "เย็นชา", "sample_th": "แกเป็นใครกัน"}],
    "narration": {"pov": "บุรุษที่สาม", "register": "ภาษาพูด", "humor_style": "ตลกหน้าตาย", "rhythm": "สั้น"},
    "dna": [{"code": "D1", "name": "สวนกลับทันที", "how_th": "โดนดูถูกแล้วสวนในบรรทัดถัดไป",
             "examples": [{"chapter": 3, "what_th": "ถอนหมั้นกลางลาน"}]}],
    "hooks": [{"code": "H1", "name": "คำพูดเด็ด", "how_th": "จบด้วยประโยคเด็ด",
               "example": {"chapter": 2, "what_th": "ประโยคสั้น"}, "use_when": "หลังฉากสะใจ"}],
    "running_gags": [{"gag": "หมาพูดได้", "first_chapter": 8, "reuse_th": "ให้หมาบ่น"}],
    "zones": [{"range": "41–200", "symptom": "บรรยายยาว", "cause": "ไม่มีบทพูด",
               "prescription": ["เปลี่ยนบรรยายเป็นบทพูด"], "use_dna": ["D1"], "rotate_hooks": ["H1"],
               "avoid": "ห้ามจบด้วยบรรยาย"}],
    "risk_edits": [{"item": "凌迟", "chapters": "60", "action": "ตัดภาพ", "replacement_th": "ถูกประหาร"}],
    "cleanup": ["ลบโน้ตนักเขียน"], "cut_merge": [], "paywall_advice": "ติดเหรียญตอน 21",
    "limitations": "ไม่มี",
}


class TestProfile(unittest.TestCase):
    def setUp(self):
        self.nv = sample.from_text(TXT, "x.txt")
        self.p = enhance.build_profile(self.nv)

    def test_endings(self):
        self.assertEqual(enhance.ending_type("abc\n“你好。”"), "บทพูด")
        self.assertEqual(enhance.ending_type("他会来吗？"), "คำถาม")
        self.assertEqual(enhance.ending_type("草！"), "อุทาน")
        self.assertEqual(enhance.ending_type("她笑了。\n【本书女主冷血无情，想看小白花的请留步。】"), "ประโยคสั้น")

    def test_flat_zone_found_after_early(self):
        self.assertEqual(self.p.chapters, 200)
        self.assertEqual(self.p.early_n, 20)
        self.assertTrue(self.p.flat_segments)
        self.assertTrue(all(s["from"] > 40 for s in self.p.flat_segments))
        self.assertIn(50, self.p.note_chapters)
        self.assertIn(("凌迟", 1, [60]), self.p.risks)
        self.assertEqual(self.p.names[0][0], "唐念念")

    def test_input_has_early_and_late(self):
        inp = enhance.build_input(self.nv, self.p, "My Novel", 21)
        self.assertIn("ตอนที่ 1: 第1章 标题1", inp)
        self.assertIn("[ตอน 4 |", inp)
        self.assertIn("สถิติต่ำ", inp)
        self.assertIn("ตอนแรกที่ติดเหรียญ: 21", inp)


class _FakeSSE(BaseHTTPRequestHandler):
    seen = {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        _FakeSSE.seen = {"body": body, "beta": self.headers.get("anthropic-beta")}
        text = json.dumps(DATA, ensure_ascii=False)
        events = [
            ("message_start", {"type": "message_start", "message": {
                "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5", "content": [],
                "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 50000, "output_tokens": 1}}}),
            ("content_block_start", {"type": "content_block_start", "index": 0,
                                     "content_block": {"type": "text", "text": ""}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                     "delta": {"type": "text_delta", "text": text[:50]}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                     "delta": {"type": "text_delta", "text": text[50:]}}),
            ("content_block_stop", {"type": "content_block_stop", "index": 0}),
            ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                               "usage": {"output_tokens": 10000}}),
            ("message_stop", {"type": "message_stop"}),
        ]
        out = "".join(f"event: {e}\ndata: {json.dumps(d, ensure_ascii=False)}\n\n" for e, d in events).encode()
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("content-length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


class TestGenerate(unittest.TestCase):
    def test_stream_and_markdown(self):
        nv = sample.from_text(TXT, "x.txt")
        p = enhance.build_profile(nv)
        srv = HTTPServer(("127.0.0.1", 0), _FakeSSE)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            client = anthropic.Anthropic(api_key="test", base_url=f"http://127.0.0.1:{srv.server_port}")
            data, usage = enhance.generate(nv, p, "My Novel", 21, client=client)
        finally:
            srv.shutdown()
            srv.server_close()
        body = _FakeSSE.seen["body"]
        self.assertTrue(body["stream"])
        self.assertEqual(body["model"], "claude-opus-5-5")
        self.assertEqual(body["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", _FakeSSE.seen["beta"])
        self.assertEqual(usage["input_tokens"], 50000)
        self.assertEqual(usage["output_tokens"], 10000)
        md = enhance.to_markdown(nv, p, data, "My Novel")
        self.assertIn("ห้ามดึงหรือย้ายเนื้อหาข้ามตอน", md)
        self.assertIn("| 唐念念 | ถังเนี่ยนเนี่ยน | ตัวละคร | นางเอก |", md)
        self.assertIn("**D1 สวนกลับทันที**", md)
        self.assertIn("### ตอน 41–200", md)
        self.assertIn("**ใช้ DNA:** D1 · **หมุนฮุก:** H1", md)


if __name__ == "__main__":
    unittest.main()
