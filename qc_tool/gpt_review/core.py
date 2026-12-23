"""ตรวจความค้างคา/น่าติดตามของนิยายที่แปลไทยแล้ว ด้วย GPT (OpenAI API)

ส่งทีละตอน ให้โมเดลให้คะแนน มาร์กจุดที่ต้องแก้ (อ้างข้อความจริงในตอน) บอกวิธีแก้
แล้วโค้ดนี้หาตำแหน่งของข้อความนั้นเอง จึงมาร์กลงเนื้อหาได้แม่น ไม่ต้องเชื่อเลขบรรทัดที่โมเดลเดา
"""
from __future__ import annotations

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

# ---------- แยกตอน ----------
CH_RE = re.compile(
    r"^[ \t#*]*(?:ตอนที่|ตอน|บทที่|บท|chapter|ch\.?|episode|ep\.?|第)[ \t]*"
    r"(\d+|[零一二三四五六七八九十百]+)[ \t]*(?:章|话|话)?[^\n]{0,70}$",
    re.I | re.M,
)


@dataclass
class Chapter:
    no: int
    title: str
    body: str


def split_chapters(text: str, pattern: str | None = None) -> list[Chapter]:
    """แยกตามหัวตอนที่ขึ้นต้นบรรทัด เช่น "ตอนที่ 12 ชื่อตอน" / "บทที่ 3" / "Chapter 5" / "第7章"
    ไม่เจอหัวตอนเลยให้ถือทั้งไฟล์เป็นตอนเดียว (หรือส่ง pattern ของคุณเองเป็น regex ที่ match ทั้งบรรทัดหัวตอน)"""
    text = text.replace("\r\n", "\n").replace("\ufeff", "")
    rx = re.compile(pattern, re.M) if pattern else CH_RE
    ms = [m for m in rx.finditer(text) if len(m.group(0).strip()) <= 90]
    if not ms:
        return [Chapter(1, "(ทั้งไฟล์)", text.strip())]
    out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        body = text[m.end():end].strip()
        head = m.group(0).strip(" \t#*")
        n = re.search(r"\d+", head)
        out.append(Chapter(int(n.group(0)) if n else i + 1, head, body))
    return [c for c in out if c.body]


# ---------- prompt ----------
RULES = """กฎเหล็กของทีม (ห้ามฝ่าฝืนในทุกคำแนะนำ):
1. ห้ามเสนอให้ดึงหรือย้ายเนื้อหาข้ามตอน ท้ายตอนแผ่วแค่ไหนก็ห้ามเอาเนื้อหาของตอนถัดไปมาใส่ ต้องแก้ด้วยวัตถุดิบที่อยู่ในตอนนี้เท่านั้น
2. ห้ามเสนอให้เฉลยหรือบอกใบ้ล่วงหน้าทุกรูปแบบ ห้ามใช้ประโยคแนว "ใครจะรู้ว่า…" "ภายหลังจึงรู้ว่า…"
3. ห้ามแต่งเหตุการณ์ใหม่ที่ไม่มีในตอนนี้ ปรับได้เฉพาะวิธีเล่า จังหวะ ลำดับภาพ บทพูด และจุดที่ตัดจบตอน
4. ห้ามให้วิธีแก้เป็นแพทเทิร์นเดียวกันทุกจุด วิธีแก้ต้องมาจากเนื้อหาตรงนั้นและหลากหลาย
5. ปมที่ทิ้งไว้ท้ายตอนต้องเป็นปมที่ตอนถัดไปตอบได้จริง ห้ามเสนอการหลอกล่อให้คนอ่านผิดหวัง"""

ISSUE_KINDS = "ต้นตอนอ่อน | ช่วงกลางยืด/ไม่มีแรงขับ | บทพูดแบน | ไม่มีความขัดแย้ง/เดิมพัน | จังหวะช้า | ท้ายตอนปิดสนิทเกินไป | ท้ายตอนค้างแต่แผ่ว | ท้ายตอนค้างแบบหลอก | ปมตอนก่อนไม่ถูกต่อ | ภาษาแปลแข็ง/อ่านสะดุด | อื่น ๆ"

SYSTEM = f"""คุณคือบรรณาธิการนิยายออนไลน์ไทยที่ตัดสินจากมุมคนอ่านที่ต้องกดตอนต่อไป งานคือเช็กว่าตอนที่แปลเสร็จแล้วนี้ "ค้างคา น่าติดตาม น่าอ่านต่อ" แค่ไหน
ชี้จุดที่ต้องแก้ให้เจาะจงว่าตรงไหน แก้ยังไง ห้ามตอบกว้าง ๆ

{RULES}

วิธีให้คะแนน (1–10 ตามที่คนอ่านรู้สึกจริง อย่าให้สูงเพื่อเอาใจ):
- hook_open = ย่อหน้าแรก ๆ ดึงให้อ่านต่อได้ไหม
- tension = แรงขับ/ความขัดแย้ง/เดิมพันตลอดตอน
- ending_pull = ท้ายตอนทำให้อยากกดตอนต่อไป (หรือจ่ายเหรียญ) แค่ไหน
- read_on = ภาพรวมความอยากอ่านต่อ

ตอบเป็น JSON object เดียวเท่านั้น ไม่มีข้อความอื่น ภาษาไทยทั้งหมด:
{{"scores":{{"hook_open":0,"tension":0,"ending_pull":0,"read_on":0}},
"ending_type":"แบบที่ท้ายตอนปิด เช่น ปมค้าง/พลิกสถานการณ์/บทพูดตัดจบ/ปิดสนิท",
"verdict":"ผ่าน | ควรแก้ | ต้องแก้",
"summary":"ภาพรวม 2-3 ประโยค",
"strengths":["จุดที่ดีและควรรักษาไว้"],
"issues":[{{"quote":"ข้อความจริงจากตอน คัดลอกตรงตัวอักษร 15-60 ตัวอักษร ณ จุดที่มีปัญหา","kind":"หนึ่งใน: {ISSUE_KINDS}","severity":"สูง | กลาง | ต่ำ","problem":"ปัญหาตรงนี้คืออะไร ทำไมคนอ่านถึงหลุด","fix":"แก้ยังไง เป็นขั้นตอนที่ทำได้เลยด้วยวัตถุดิบในตอนนี้","example_th":"ตัวอย่างประโยค/ย่อหน้าที่เขียนใหม่ (ไม่เกิน 3 ประโยค) หรือ \\"\\" ถ้าไม่จำเป็น"}}]}}
issues เรียงจากสำคัญสุด 3-10 รายการ (ตอนที่ดีมากให้น้อยลงได้) ต้องมีรายการเกี่ยวกับท้ายตอนเสมอ ถ้าท้ายตอนไม่ดี"""


def ramp_target(chapter_no: int, paywall: int | None, ramp_n: int = 10) -> int | None:
    """คะแนน ending_pull ขั้นต่ำที่ควรได้ในช่วงไต่ระดับก่อนติดเหรียญ (6 → 9) ตอนอื่นคืน None"""
    if not paywall or not (paywall - ramp_n <= chapter_no < paywall):
        return None
    k = chapter_no - (paywall - ramp_n)            # 0..ramp_n-1
    return round(6 + 3 * k / max(1, ramp_n - 1))


def build_user(ch: Chapter, prev_tail: str = "", next_head: str = "", paywall: int | None = None, title: str = "") -> str:
    L = [f"นิยาย: {title or '-'}", f"ตอนที่ตรวจ: {ch.no} {ch.title}"]
    t = ramp_target(ch.no, paywall)
    if paywall and ch.no == paywall - 1:
        L.append(f"** ตอนนี้คือตอนฟรีสุดท้าย (ตอน {paywall} เริ่มติดเหรียญ) ท้ายตอนต้องค้างที่สุดในเรื่อง ตรวจท้ายตอนเข้มเป็นพิเศษ และเสนอทางแก้ท้ายตอน 2 แบบที่ต่างกัน **")
    elif t:
        L.append(f"** ตอนนี้อยู่ในช่วงไต่ระดับก่อนติดเหรียญ (ตอน {paywall} เริ่มติดเหรียญ) ความเข้มข้นและแรงดึงท้ายตอนควรไม่ต่ำกว่า {t}/10 ถ้าต่ำกว่านั้นให้ชี้ว่าต้องเพิ่มอะไร **")
    if prev_tail:
        L += ["", "[อ้างอิงเท่านั้น: ท้ายตอนก่อนหน้า ใช้เช็กว่าตอนนี้ต่อปมถูกไหม ห้ามนำมาเป็นวัตถุดิบแก้ตอนนี้]", prev_tail]
    L += ["", "[เนื้อหาตอนที่ตรวจ]", ch.body]
    if next_head:
        L += ["", "[อ้างอิงเท่านั้น: ต้นตอนถัดไป ใช้เช็กว่าปมท้ายตอนนี้ถูกตอบจริงไหม ห้ามเอามาใส่ในคำแนะนำ ห้ามเฉลย]", next_head]
    return "\n".join(L)


def full_prompt(ch: Chapter, **kw) -> str:
    """ข้อความเดียวสำหรับก๊อปไปวางในแชท ChatGPT ตรง ๆ (ไม่ต้องใช้ API)"""
    return SYSTEM + "\n\n===== ข้อมูล =====\n" + build_user(ch, **kw)


# ---------- เรียก GPT ----------
def make_client(api_key: str | None = None):
    from openai import OpenAI
    return OpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY"))


def _json(s: str) -> dict:
    s = (s or "").strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    try:
        return json.loads(s)
    except Exception:
        a, b = s.find("{"), s.rfind("}")
        return json.loads(s[a:b + 1])


def call_gpt(client, model: str, system: str, user: str, retries: int = 3) -> dict:
    last = None
    for i in range(retries):
        try:
            r = client.chat.completions.create(
                model=model, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            return _json(r.choices[0].message.content)
        except Exception as e:                       # rate limit / JSON พัง / เครือข่าย
            last = e
            time.sleep(min(30, 2 ** (i + 1)))
    raise RuntimeError(f"เรียก GPT ไม่สำเร็จ: {last}")


# ---------- หาตำแหน่ง + ทำผลลัพธ์ ----------
def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s)


def locate(body: str, quote: str) -> tuple[int, int] | None:
    """คืน (start, end) ของข้อความอ้างอิงในตอน ถ้าโมเดลคัดลอกคลาดเล็กน้อย (เว้นวรรค/ขึ้นบรรทัด) ก็ยังหาเจอ"""
    q = (quote or "").strip().strip("\"'“”")
    if len(q) < 6:
        return None
    i = body.find(q)
    if i >= 0:
        return i, i + len(q)
    # เทียบแบบไม่สนช่องว่าง โดยเก็บแผนที่ตำแหน่งกลับ
    idx = [k for k, c in enumerate(body) if not c.isspace()]
    flat = "".join(body[k] for k in idx)
    nq = _norm(q)
    j = flat.find(nq)
    if j < 0 and len(nq) > 24:
        j = flat.find(nq[:24])                        # ลองเทียบแค่ต้นประโยค
        if j >= 0:
            return idx[j], idx[min(len(idx) - 1, j + len(nq) - 1)] + 1
    if j < 0:
        return None
    return idx[j], idx[j + len(nq) - 1] + 1


def analyse(ch: Chapter, raw: dict, paywall: int | None = None) -> dict:
    sc = {k: int(round(float((raw.get("scores") or {}).get(k, 0) or 0))) for k in ("hook_open", "tension", "ending_pull", "read_on")}
    issues = []
    for it in raw.get("issues") or []:
        pos = locate(ch.body, it.get("quote", ""))
        para = ch.body.count("\n", 0, pos[0]) + 1 if pos else None
        issues.append({"quote": str(it.get("quote", "")), "kind": str(it.get("kind", "")), "severity": str(it.get("severity", "")),
                       "problem": str(it.get("problem", "")), "fix": str(it.get("fix", "")), "example_th": str(it.get("example_th", "")),
                       "start": pos[0] if pos else None, "end": pos[1] if pos else None, "line": para})
    need = ramp_target(ch.no, paywall)
    below = bool(need and sc["ending_pull"] < need)
    verdict = str(raw.get("verdict", ""))
    if below and verdict == "ผ่าน":
        verdict = "ควรแก้"
    issues.sort(key=lambda x: (x["start"] is None, x["start"] or 0))
    return {"chapter": ch.no, "title": ch.title, "chars": len(ch.body), "scores": sc, "ending_type": str(raw.get("ending_type", "")),
            "verdict": verdict, "summary": str(raw.get("summary", "")), "strengths": [str(x) for x in raw.get("strengths") or []],
            "issues": issues, "ramp_target": need, "below_ramp": below}


def review_all(chapters: list[Chapter], client, model: str, title: str = "", paywall: int | None = None,
               only: set[int] | None = None, done: dict | None = None, workers: int = 3, progress=None, ctx_chars: int = 400,
               errors: list | None = None, on_result=None) -> dict:
    """ตรวจทุกตอน (หรือเฉพาะ `only`) ข้ามตอนที่มีผลแล้วใน `done` คืน {เลขตอน: ผล}
    ตอนที่เรียก GPT ไม่สำเร็จจะไม่ทำให้ทั้งงานล้ม แต่ถูกบันทึกใน `errors` (รันซ้ำจะลองใหม่เฉพาะตอนนั้น)
    on_result(done) ถูกเรียกทุกครั้งที่เสร็จหนึ่งตอน ใช้เซฟไฟล์ระหว่างทาง"""
    done = dict(done or {})
    todo = [i for i, c in enumerate(chapters) if (only is None or c.no in only) and str(c.no) not in done]

    def one(i):
        c = chapters[i]
        try:
            prev = chapters[i - 1].body[-ctx_chars:] if i > 0 else ""
            nxt = chapters[i + 1].body[:ctx_chars] if i + 1 < len(chapters) else ""
            raw = call_gpt(client, model, SYSTEM, build_user(c, prev, nxt, paywall, title))
            return c.no, analyse(c, raw, paywall), None
        except Exception as e:
            return c.no, None, f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(max(1, workers)) as ex:
        for n, (no, res, err) in enumerate(ex.map(one, todo), 1):
            if res is not None:
                done[str(no)] = res
                if on_result:
                    on_result(done)
            elif errors is not None:
                errors.append((no, err))
            if progress:
                progress(n, len(todo), no)
    return done


# ---------- รายงาน ----------
def annotate(ch: Chapter, res: dict) -> str:
    """เนื้อหาตอน + ใส่ 【แก้#n】 ต่อท้ายข้อความที่มีปัญหา + ตารางวิธีแก้ท้ายตอน"""
    marks = [(it["end"], n) for n, it in enumerate(res["issues"], 1) if it["end"] is not None]
    text, last = [], 0
    for end, n in sorted(marks):
        text.append(ch.body[last:end]); text.append(f"【แก้#{n}】"); last = end
    text.append(ch.body[last:])
    out = ["".join(text), "", "---"]
    for n, it in enumerate(res["issues"], 1):
        where = f"บรรทัด {it['line']}" if it["line"] else "หาตำแหน่งไม่เจอ (ดูข้อความอ้างอิง)"
        out += [f"**#{n} [{it['severity']}] {it['kind']}** — {where}", f"> {it['quote']}", f"- ปัญหา: {it['problem']}", f"- วิธีแก้: {it['fix']}"]
        if it["example_th"]:
            out.append(f"- ตัวอย่างเขียนใหม่: {it['example_th']}")
        out.append("")
    return "\n".join(out)


def report_md(chapters: list[Chapter], results: dict, title: str = "", paywall: int | None = None) -> str:
    by = {c.no: c for c in chapters}
    rows = [results[k] for k in sorted(results, key=int)]
    L = [f"# รายงานความค้างคา/น่าติดตาม: {title or '-'}", ""]
    if paywall:
        L.append(f"ตอนแรกที่ติดเหรียญ: {paywall} (ช่วงไต่ระดับตอน {max(1, paywall - 10)}–{paywall - 1})\n")
    L += ["| ตอน | เปิด | แรงขับ | ท้ายตอน | อ่านต่อ | ผล | ท้ายตอนปิดแบบ | หมายเหตุ |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        s = r["scores"]
        note = f"ต่ำกว่าเกณฑ์ไต่ระดับ ({r['ramp_target']})" if r["below_ramp"] else ""
        L.append(f"| {r['chapter']} | {s['hook_open']} | {s['tension']} | {s['ending_pull']} | {s['read_on']} | {r['verdict']} | {r['ending_type']} | {note} |")
    bad = [r for r in rows if r["verdict"] != "ผ่าน"]
    L += ["", f"ตรวจแล้ว {len(rows)} ตอน ต้องแก้/ควรแก้ {len(bad)} ตอน: " + (", ".join(str(r['chapter']) for r in bad) or "-"), ""]
    for r in rows:
        L += [f"## ตอน {r['chapter']} {r['title']}", f"**{r['verdict']}** — {r['summary']}", ""]
        if r["strengths"]:
            L += ["จุดที่ดี: " + "; ".join(r["strengths"]), ""]
        if r["issues"]:
            L += ["จุดที่ต้องแก้ (เรียงตามตำแหน่งในตอน):", ""]
            for n, it in enumerate(r["issues"], 1):
                where = f"บรรทัด {it['line']}" if it["line"] else "ไม่พบตำแหน่ง"
                L += [f"{n}. **[{it['severity']}] {it['kind']}** ({where}) — “{it['quote']}”",
                      f"   - ปัญหา: {it['problem']}", f"   - วิธีแก้: {it['fix']}"]
                if it["example_th"]:
                    L.append(f"   - ตัวอย่าง: {it['example_th']}")
            L.append("")
    return "\n".join(L)
