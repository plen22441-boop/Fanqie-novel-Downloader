"""สร้าง "ชุดคำสั่งเสริมแต่งเฉพาะเรื่อง" จากไฟล์ txt ทั้งเรื่อง

ขั้นที่ 1 (สคริปต์ ฟรี): อ่านทุกตอน วัดบทพูด การปิดท้ายตอน โน้ตนักเขียน คำเสี่ยง
            หาช่วงที่แผ่วเทียบกับช่วงต้นเรื่อง และดึงชื่อที่ใช้บ่อยเป็นร่างอภิธานศัพท์
ขั้นที่ 2 (Claude): อ่านตอนแรก ๆ เพื่อสกัด "DNA การเล่า" ของเรื่อง แล้วเขียนใบสั่งแก้
            ให้ช่วงที่แผ่ว โดยใช้เทคนิคจากตอนแรก ๆ ของเรื่องเอง
ผลลัพธ์: ไฟล์ markdown ใช้เป็นภาคผนวกคู่กับชุดคำสั่ง QC บรรณาธิการ
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field

import anthropic

from qc_tool.sample import Novel

MODEL = "claude-opus-5-5"

NOTE_RE = re.compile(r"求(?:票|月票|推荐|打赏|书架|五星|好评|收藏)|加更|请假|作者有话|感谢.{0,10}(?:打赏|礼物)|催更|断更|宝子们")
AUTHOR_TAIL_RE = re.compile(r"(?:\n|^)\s*[【\[（(][^\n]{0,300}[】\]）)]\s*$")
RISK_WORDS = ["凌迟", "竹签", "活埋", "剥皮", "人皮", "分尸", "肢解", "五马分尸", "砍头", "斩首",
              "自杀", "跳楼", "割腕", "拐卖", "人贩", "强暴", "侵犯", "下药", "床照",
              "小鬼子", "鬼子", "日本鬼", "棒子", "割委会", "红卫兵", "批斗", "文革",
              "屎", "贱人", "婊"]
NOT_NAMES = {"任务", "任何", "闻言", "方向", "方面", "方法", "方便", "高兴", "高声", "马上", "马车", "向前", "向着",
             "于是", "林子", "石头", "江湖", "金色", "白色", "云层", "云朵", "龙头", "钱包", "钱了", "钱的", "钱呢",
             "钱啊", "许多", "许久", "周围", "叶子", "黄色", "白天", "白了", "常常", "江边", "孙女", "孙子", "毛巾",
             "程度", "苏醒", "汤药", "向来", "戴着", "严肃", "严重", "龚", "温柔", "孔雀", "段时间", "雷声", "史上",
             "陆续", "安静", "齐齐", "齐声", "齐了", "唐突", "田里", "田地", "夏天", "秦岭", "顾不上", "邵", "武功"}
SURNAMES = ("王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董袁潘于蒋蔡余杜叶程苏"
            "魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚"
            "邵万钱严覃武戴莫孔向汤齐柳乔庄闻萧裴楚洛凌苗云")
NAME_RE = re.compile(rf"(?:欧阳|上官|司马|诸葛|慕容|[{SURNAMES}])[\u4e00-\u9fa5]{{1,2}}"
                     r"(?=[说道笑问喊叫：，。！？的看点想听走])")
SEGMENTS = 20
EARLY_END_CHAPTERS = 30


@dataclass
class ChapterStat:
    idx: int            # นับจาก 0
    chars: int
    dq: float           # จำนวนเครื่องหมายคำพูดเปิด ต่อ 1,000 ตัวอักษร
    ending: str         # ประเภทการปิดท้ายตอน
    note: bool          # มีโน้ตนักเขียน


@dataclass
class Profile:
    title: str
    chapters: int
    early_n: int
    stats: list[ChapterStat]
    segments: list[dict]
    flat_segments: list[dict]
    names: list[tuple[str, int, int]]          # (ชื่อ, จำนวนครั้ง, ตอนแรกที่เจอ)
    risks: list[tuple[str, int, list[int]]]   # (คำ, จำนวนครั้ง, ตอนที่เจอบ่อย)
    note_chapters: list[int] = field(default_factory=list)


def _strip_tail_note(text: str) -> str:
    """ตัดโน้ตนักเขียนที่อยู่ท้ายตอน เช่น 【本书女主…】 ก่อนดูการปิดท้ายตอน"""
    t = text.rstrip()
    for _ in range(3):
        m = AUTHOR_TAIL_RE.search(t)
        if not m:
            break
        t = t[:m.start()].rstrip()
    lines = t.split("\n")
    while lines and NOTE_RE.search(lines[-1]) and len(lines) > 1:
        lines.pop()
    return "\n".join(lines).rstrip()


def ending_type(text: str) -> str:
    t = _strip_tail_note(text)
    last = t.split("\n")[-1].strip() if t else ""
    tail = last[-40:]
    if not last:
        return "ว่าง"
    if last.endswith(("”", "」", "』")):
        return "บทพูด"
    if "？" in tail or last.endswith("?"):
        return "คำถาม"
    if last.endswith(("……", "…")):
        return "ค้าง"
    if last.endswith(("！", "!")):
        return "อุทาน"
    if len(last) <= 20:
        return "ประโยคสั้น"
    return "บรรยาย"


PUNCHY = {"บทพูด", "คำถาม", "ค้าง", "อุทาน", "ประโยคสั้น"}


def chapter_stats(nv: Novel) -> list[ChapterStat]:
    out = []
    for i in range(len(nv.titles)):
        t = nv.texts.get(i, "")
        n = len(re.sub(r"\s", "", t)) or 1
        out.append(ChapterStat(i, n, t.count("“") / n * 1000, ending_type(t), bool(NOTE_RE.search(t))))
    return out


def _bare_title(t: str) -> str:
    return re.sub(r"^第\s*\S+?章\s*", "", t)


def _title_words(titles: list[str]) -> list[str]:
    c: Counter = Counter()
    for t in titles:
        t = _bare_title(t)
        t = re.sub(r"[（(]?[一二三四五六七八九十\d]+[）)]?$", "", t)
        for k in range(len(t) - 1):
            bg = t[k:k + 2]
            if re.fullmatch(r"[\u4e00-\u9fa5]{2}", bg):
                c[bg] += 1
    return [w for w, n in c.most_common(4) if n >= 3]


def build_profile(nv: Novel) -> Profile:
    n = len(nv.titles)
    st = chapter_stats(nv)
    early_n = max(10, min(EARLY_END_CHAPTERS, n // 10 or 1))
    early = st[:early_n]
    base_dq = sum(s.dq for s in early) / len(early) or 1
    base_punch = sum(s.ending in PUNCHY for s in early) / len(early) or 0.01

    segs = []
    for k in range(SEGMENTS):
        a, b = n * k // SEGMENTS, n * (k + 1) // SEGMENTS
        if b <= a:
            continue
        part = st[a:b]
        dq = sum(s.dq for s in part) / len(part)
        punch = sum(s.ending in PUNCHY for s in part) / len(part)
        notes = sum(s.note for s in part)
        score = 0.5 * min(dq / base_dq, 1.5) + 0.5 * min(punch / base_punch, 1.5)
        segs.append({"from": a + 1, "to": b, "dq": round(dq, 1), "dq_vs_early": round(dq / base_dq, 2),
                     "punchy_endings": round(punch, 2), "punch_vs_early": round(punch / base_punch, 2),
                     "author_notes": notes, "avg_chars": round(sum(s.chars for s in part) / len(part)),
                     "title_repeats": _title_words(nv.titles[a:b]), "score": round(score, 2)})
    later = [s for s in segs if s["from"] > early_n]
    flat = sorted(later, key=lambda s: s["score"])[:6]
    flat = sorted([s for s in flat if s["score"] < 0.95] or flat[:3], key=lambda s: s["from"])

    allt = "\n".join(nv.texts.get(i, "") for i in range(n))
    cnt = Counter(NAME_RE.findall(allt))
    first: dict[str, int] = {}
    for i in range(n):
        t = nv.texts.get(i, "")
        for name in cnt:
            if name not in first and name in t:
                first[name] = i + 1
    names = [(k, v, first.get(k, 0)) for k, v in cnt.most_common(110) if v >= 8 and k not in NOT_NAMES][:70]

    risks = []
    for w in RISK_WORDS:
        per = [(i + 1, nv.texts.get(i, "").count(w)) for i in range(n)]
        per = [p for p in per if p[1]]
        if per:
            tot = sum(c for _, c in per)
            top = [c for c, _ in sorted(per, key=lambda p: -p[1])[:6]]
            risks.append((w, tot, sorted(top)))
    risks.sort(key=lambda r: -r[1])
    return Profile(nv.title, n, early_n, st, segs, flat, names, risks,
                   [s.idx + 1 for s in st if s.note])


def _clip(t: str, a: int, b: int = 0) -> str:
    t = re.sub(r"\n+", "\n", t).strip()
    if len(t) <= a + b + 20:
        return t
    return t[:a] + ("\n……\n" + t[-b:] if b else "……")


def build_input(nv: Novel, p: Profile, target: str, paywall: int | None) -> str:
    L = [f"ชื่อเรื่อง: {nv.title}", f"ผู้เขียน: {nv.author or '-'}", f"จำนวนตอน: {p.chapters}",
         f"เว็บที่จะลง: {target}", f"ตอนแรกที่ติดเหรียญ: {paywall or 'ยังไม่กำหนด'}",
         "", "คำโปรยต้นฉบับ:", nv.abstract or "-", "",
         f"## สถิติช่วงต้นเรื่อง (ตอน 1–{p.early_n}) ใช้เป็นมาตรฐานความสนุกของเรื่องนี้",
         "## สถิติทุก 5% ของเรื่อง (dq = บทพูดต่อ 1,000 ตัวอักษร, punchy = สัดส่วนตอนที่ปิดท้ายด้วยบทพูด/คำถาม/อุทาน/ประโยคสั้น, "
         "score < 1 = ต่ำกว่าช่วงต้นเรื่อง, title_repeats = คำที่ซ้ำในชื่อตอน)"]
    for s in p.segments:
        L.append(f"- ตอน {s['from']}–{s['to']}: dq {s['dq']} ({s['dq_vs_early']}x) punchy {s['punchy_endings']} "
                 f"({s['punch_vs_early']}x) โน้ตนักเขียน {s['author_notes']} ยาวเฉลี่ย {s['avg_chars']} "
                 f"ชื่อตอนซ้ำ {','.join(s['title_repeats']) or '-'} score {s['score']}")
    L += ["", f"ตอนที่มีโน้ตนักเขียน ({len(p.note_chapters)} ตอน): {', '.join(map(str, p.note_chapters[:80]))}",
          "", "## ชื่อที่ปรากฏบ่อย (ร่างอภิธานศัพท์: ชื่อ ×จำนวนครั้ง @ตอนแรกที่เจอ) บางรายการอาจไม่ใช่ชื่อคน ให้คัดเอง"]
    L.append(", ".join(f"{a}×{b}@{c}" for a, b, c in p.names))
    L += ["", "## คำเสี่ยงที่พบ (คำ ×จำนวนครั้ง : ตอนที่เจอบ่อย)"]
    L += [f"- {w} ×{c} : {', '.join(map(str, ch))}" for w, c, ch in p.risks] or ["- ไม่พบ"]

    L += ["", "## ชื่อตอนทั้งเรื่อง (สุ่มทุกช่วง)"]
    step = max(1, p.chapters // 160)
    L += [f"{i + 1}. {_bare_title(nv.titles[i])}" for i in range(0, p.chapters, step)]

    L += ["", f"## ตอนแรก ๆ (ต้นแบบความสนุกของเรื่องนี้) — ตอน 1–3 เต็มตอน (ตัดยาว)"]
    for i in range(min(3, p.chapters)):
        L += [f"===== ตอนที่ {i + 1}: {nv.titles[i]} =====", _clip(nv.texts.get(i, ""), 3500)]
    L += ["", f"## ท้ายตอนของตอน 4–{p.early_n} (ดูวิธีปิดตอนและดึงอารมณ์ของนักเขียนเอง)"]
    for i in range(3, p.early_n):
        t = _strip_tail_note(nv.texts.get(i, ""))
        L.append(f"[ตอน {i + 1} | {nv.titles[i]} | ปิดแบบ {p.stats[i].ending}] …{re.sub(chr(10), ' ', t[-260:])}")

    L += ["", "## ตัวอย่างตลอดเรื่องหลังช่วงต้น (ต้นตอน + ท้ายตอน) ช่วงที่สถิติต่ำได้ตัวอย่างมากกว่า"]
    flat_from = {s["from"] for s in p.flat_segments}
    for s in p.segments:
        if s["to"] <= p.early_n:
            continue
        a, b = max(s["from"] - 1, p.early_n), s["to"] - 1
        low = s["from"] in flat_from
        picks = sorted({a + (b - a) // 4, a + (b - a) * 3 // 4}) if low else [a + (b - a) // 2]
        L.append(f"### ตอน {s['from']}–{s['to']} (score {s['score']}{' สถิติต่ำ' if low else ''})")
        for i in picks:
            t = _strip_tail_note(nv.texts.get(i, ""))
            L += [f"===== ตอนที่ {i + 1}: {nv.titles[i]} | ปิดแบบ {p.stats[i].ending} =====",
                  _clip(t, 600, 350) if low else _clip(t, 300, 250)]
    return "\n".join(L)


SYSTEM = """คุณเป็นบรรณาธิการนิยายแปลจีน-ไทยที่ทำ "ชุดคำสั่งเสริมแต่งเฉพาะเรื่อง" ให้ทีมแปลและ AI เกลาภาษา
ใช้คู่กับชุดคำสั่ง QC บรรณาธิการหลักของทีม ชุดคำสั่งนี้ต้องบอกว่าเรื่องนี้ "สนุกด้วยวิธีไหน" และ "ตอนหลังที่แผ่วต้องแก้อย่างไร"

หลักคิดของทีม (สำคัญที่สุด):
- ตอนแรก ๆ ของนิยายมักสนุกที่สุด ให้สกัดวิธีเล่า วิธีดึงอารมณ์ วิธีปิดท้ายตอน มุกประจำ และน้ำเสียงตัวละคร
  จากตอนแรก ๆ ของเรื่องนี้เอง (DNA ของเรื่อง) แล้วเอาไปใช้แก้ช่วงหลังที่แผ่ว ไม่ใช่ใช้สูตรสำเร็จจากเรื่องอื่น
- ห้ามดึงหรือย้ายเนื้อหาข้ามตอนเด็ดขาด เช่น ท้ายตอน 1 แผ่วก็ห้ามเอาเนื้อหาตอน 2 มาใส่ ต้องแก้ด้วยวัตถุดิบในตอน 1 เท่านั้น
- ห้ามเฉลยหรือบอกใบ้สิ่งที่ยังไม่เกิดในตอนนั้นทุกรูปแบบ
- ห้ามใช้แพทเทิร์นการเสริมแบบเดียวซ้ำ ๆ ทุกตอน วิธีเสริมต้องมาจากเนื้อหาของตอนนั้นและหมุนเวียนหลายแบบ
- ปรับโครงย่อยภายในตอนได้ตามเหมาะสม (สลับลำดับย่อหน้าในตอนเดียวกัน ย่อฉากที่ซ้ำ เปลี่ยนจุดเน้น)
  แต่ห้ามเปลี่ยนเหตุการณ์หลัก ผลลัพธ์ ใครรู้อะไรเมื่อไหร่ และความสัมพันธ์หลัก

กติกาการเขียนผลลัพธ์:
- ภาษาไทยทั้งหมด ยกเว้นช่อง source ของอภิธานศัพท์ที่ต้องเป็นคำจีนต้นฉบับ
- ทุกเทคนิคใน DNA และคลังฮุกต้องอ้างเลขตอนช่วงต้นที่เป็นตัวอย่างจริงจากข้อมูลที่ให้ และเล่าตัวอย่างเป็นภาษาไทยสั้น ๆ
- ห้ามแต่งเหตุการณ์ที่ไม่มีในข้อมูล ถ้าข้อมูลไม่พอให้บอกในช่อง limitations
- ชื่อคนให้ถอดเสียงจากจีนกลางเป็นไทยแบบอ่านง่าย คงที่ตลอดเรื่อง แยก "ตำแหน่ง/คำเรียก" ออกจาก "ชื่อ"
- ช่วงแผ่ว: ใช้สถิติเป็นสัญญาณเบื้องต้น แต่ตัดสินจากตัวอย่างเนื้อหาและชื่อตอนด้วย ช่วงต้นเรื่องที่สนุกไม่ต้องใส่
- ใบสั่งแก้ของแต่ละช่วงต้องต่างกันตามปัญหาของช่วงนั้น และระบุรหัสเทคนิค DNA/ฮุกที่ใช้ (ห้ามทุกช่วงใช้ชุดเดียวกัน)
- คลังฮุกต้องมีอย่างน้อย 6 แบบที่ต่างกันจริง มาจากวิธีที่นักเขียนเรื่องนี้ใช้ในตอนแรก ๆ
- คำเสี่ยง: เสนอทางแก้ที่ยังรักษาเนื้อเรื่อง เช่น ลดรายละเอียด ตัดภาพ หรือใช้คำกลาง"""

_EX = {"type": "object", "properties": {"chapter": {"type": "integer"}, "what_th": {"type": "string"}},
       "required": ["chapter", "what_th"], "additionalProperties": False}
_S = {"type": "string"}
_SA = {"type": "array", "items": _S}

SCHEMA = {
    "type": "object",
    "properties": {
        "thai_title_ideas": _SA,
        "story_core_th": {"type": "string", "description": "เรื่องนี้ขายอะไร ผู้อ่านมาอ่านเพราะอะไร 2-3 ประโยค"},
        "glossary": {"type": "array", "items": {"type": "object", "properties": {
            "source": _S, "thai": _S,
            "kind": {"type": "string", "enum": ["ตัวละคร", "คำเรียก/ตำแหน่ง", "สถานที่/องค์กร", "ศัพท์เฉพาะ", "ของวิเศษ/พลัง"]},
            "note": {"type": "string", "description": "เพศ อายุ ความสัมพันธ์ ฐานะ หรือความหมาย"}},
            "required": ["source", "thai", "kind", "note"], "additionalProperties": False}},
        "voices": {"type": "array", "items": {"type": "object", "properties": {
            "character": _S, "self_pronoun": _S, "address_others": _S, "tone": _S, "sample_th": _S},
            "required": ["character", "self_pronoun", "address_others", "tone", "sample_th"],
            "additionalProperties": False}},
        "narration": {"type": "object", "properties": {"pov": _S, "register": _S, "humor_style": _S, "rhythm": _S},
                      "required": ["pov", "register", "humor_style", "rhythm"], "additionalProperties": False},
        "dna": {"type": "array", "description": "วิธีดึงอารมณ์ที่นักเขียนใช้ในตอนแรก ๆ", "items": {
            "type": "object", "properties": {"code": {"type": "string", "description": "D1, D2, ..."},
                                             "name": _S, "how_th": _S, "examples": {"type": "array", "items": _EX}},
            "required": ["code", "name", "how_th", "examples"], "additionalProperties": False}},
        "hooks": {"type": "array", "description": "คลังวิธีปิดท้ายตอนจากตอนแรก ๆ อย่างน้อย 6 แบบ", "items": {
            "type": "object", "properties": {"code": {"type": "string", "description": "H1, H2, ..."}, "name": _S,
                                             "how_th": _S, "example": _EX, "use_when": _S},
            "required": ["code", "name", "how_th", "example", "use_when"], "additionalProperties": False}},
        "running_gags": {"type": "array", "items": {"type": "object", "properties": {
            "gag": _S, "first_chapter": {"type": "integer"}, "reuse_th": _S},
            "required": ["gag", "first_chapter", "reuse_th"], "additionalProperties": False}},
        "zones": {"type": "array", "items": {"type": "object", "properties": {
            "range": {"type": "string", "description": "เช่น 290–390"},
            "symptom": _S, "cause": _S,
            "prescription": {"type": "array", "items": _S, "description": "ขั้นตอนแก้เฉพาะช่วงนี้"},
            "use_dna": _SA, "rotate_hooks": _SA,
            "avoid": {"type": "string", "description": "สิ่งที่ห้ามทำในช่วงนี้ เช่น แพทเทิร์นที่ช่วงนี้ใช้ซ้ำอยู่แล้ว"}},
            "required": ["range", "symptom", "cause", "prescription", "use_dna", "rotate_hooks", "avoid"],
            "additionalProperties": False}},
        "risk_edits": {"type": "array", "items": {"type": "object", "properties": {
            "item": _S, "chapters": _S, "action": _S, "replacement_th": _S},
            "required": ["item", "chapters", "action", "replacement_th"], "additionalProperties": False}},
        "cleanup": _SA,
        "cut_merge": {"type": "array", "items": {"type": "object", "properties": {
            "range": _S, "action": _S, "reason": _S},
            "required": ["range", "action", "reason"], "additionalProperties": False}},
        "paywall_advice": _S,
        "limitations": _S,
    },
    "required": ["thai_title_ideas", "story_core_th", "glossary", "voices", "narration", "dna", "hooks",
                 "running_gags", "zones", "risk_edits", "cleanup", "cut_merge", "paywall_advice", "limitations"],
    "additionalProperties": False,
}


class EnhanceError(RuntimeError):
    pass


def generate(nv: Novel, p: Profile, target: str, paywall: int | None = None,
             client: anthropic.Anthropic | None = None, effort: str = "medium") -> tuple[dict, dict]:
    client = client or anthropic.Anthropic()
    user = build_input(nv, p, target, paywall)
    try:
        with client.beta.messages.stream(
            model=MODEL, max_tokens=32000,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            system=SYSTEM,
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": user}],
        ) as stream:
            resp = stream.get_final_message()
    except anthropic.AuthenticationError as e:
        raise EnhanceError("API key ไม่ถูกต้อง หรือยังไม่ได้ตั้ง ANTHROPIC_API_KEY") from e
    except anthropic.RateLimitError as e:
        raise EnhanceError("เรียกใช้ถี่เกินไป ลองใหม่อีกสักครู่") from e
    except anthropic.APIStatusError as e:
        raise EnhanceError(f"Claude API ตอบกลับผิดพลาด ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise EnhanceError("เชื่อมต่อ Claude API ไม่ได้ ตรวจอินเทอร์เน็ต") from e
    if resp.stop_reason == "refusal":
        raise EnhanceError("Claude ปฏิเสธการวิเคราะห์เนื้อหานี้")
    if resp.stop_reason == "max_tokens":
        raise EnhanceError("คำตอบยาวเกินกำหนดจนถูกตัด ลองใหม่อีกครั้ง")
    text = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise EnhanceError("อ่านผลจาก Claude ไม่ได้ (ไม่ใช่ JSON)") from e
    u = resp.usage
    return data, {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens, "model": resp.model}


FIXED_RULES = """## กฎเหล็ก (ใช้ทุกตอน ทับทุกคำสั่งอื่น)
1. **ห้ามดึงหรือย้ายเนื้อหาข้ามตอน** ไม่ว่าทิศไหน ท้ายตอนแผ่วแค่ไหนก็ห้ามเอาเนื้อหาตอนถัดไปมาใส่ ให้แก้ด้วยวัตถุดิบในตอนนั้นเท่านั้น
   (ถ้าใช้คู่กับชุดคำสั่ง QC บรรณาธิการ ให้ตั้ง **ตัดตอนใหม่: ปิด** เสมอ และห้ามใช้วิธี A ย้ายรอยตัด)
2. **ห้ามเฉลย ห้ามบอกใบ้ล่วงหน้า** ทุกรูปแบบ ตัวละครรู้ได้เท่าที่รู้ ณ ตอนนั้น ห้ามใช้ประโยคแบบ "ใครจะรู้ว่า…" "ภายหลังจึงรู้ว่า…"
3. **ห้ามแพทเทิร์นเดียวซ้ำ** ฮุกท้ายตอนรหัสเดียวกันห้ามเกิน 2 ตอนติดกัน เทคนิค DNA ต้องหมุนเวียน และต้องเลือกจากเนื้อหาของตอนนั้น ไม่ใช่ใส่สูตรเดิมทุกตอน
4. **ใช้ตอนแรก ๆ ของเรื่องนี้เป็นต้นแบบ** เวลาเกลาช่วงแผ่ว ให้ถามว่า "ถ้าเป็นช่วงต้นเรื่อง นักเขียนจะเล่าฉากนี้อย่างไร" แล้วใช้เทคนิคในหัวข้อ DNA และคลังฮุก
5. **ปรับโครงย่อยได้ภายในตอน** เช่น สลับลำดับย่อหน้า ย่อฉากที่ซ้ำ เปลี่ยนจุดเน้น ยืดจังหวะสะใจ
   แต่ห้ามเปลี่ยนเหตุการณ์หลัก ผลลัพธ์ ใครรู้อะไรเมื่อไหร่ ความสัมพันธ์หลัก และบุคลิกตัวละคร
6. ชื่อ คำเรียก สรรพนาม ต้องตรงอภิธานศัพท์ทุกตอน"""


def _list(items: list[str]) -> list[str]:
    return [f"- {x}" for x in items] or ["- ไม่มี"]


def to_markdown(nv: Novel, p: Profile, d: dict, target: str) -> str:
    L = [f"# ชุดคำสั่งเสริมแต่งเฉพาะเรื่อง — {nv.title}", "",
         f"ผู้เขียน: {nv.author or '-'} · {p.chapters} ตอน · เว็บที่จะลง: {target}", "",
         f"ชื่อไทยที่เสนอ: {' · '.join(d['thai_title_ideas'])}", "",
         f"**เรื่องนี้ขายอะไร:** {d['story_core_th']}", "",
         "> วิธีใช้: แนบไฟล์นี้เป็น \"อภิธานศัพท์ + ภาคผนวกเฉพาะเรื่อง\" คู่กับชุดคำสั่ง QC บรรณาธิการทุกครั้ง "
         "แล้วบอกช่วงตอนที่กำลังทำ เพื่อให้ใช้ใบสั่งแก้ของช่วงนั้น", "", FIXED_RULES, "",
         "## อภิธานศัพท์", "", "| ต้นฉบับ | ภาษาไทย | ประเภท | หมายเหตุ |", "|---|---|---|---|"]
    L += [f"| {g['source']} | {g['thai']} | {g['kind']} | {g['note']} |" for g in d["glossary"]]
    L += ["", "## น้ำเสียงตัวละคร", "", "| ตัวละคร | เรียกตัวเอง | เรียกคนอื่น | น้ำเสียง | ตัวอย่าง |", "|---|---|---|---|---|"]
    L += [f"| {v['character']} | {v['self_pronoun']} | {v['address_others']} | {v['tone']} | {v['sample_th']} |"
          for v in d["voices"]]
    n = d["narration"]
    L += ["", "## น้ำเสียงผู้เล่า", f"- มุมมอง: {n['pov']}", f"- ระดับภาษา: {n['register']}",
          f"- สไตล์มุก: {n['humor_style']}", f"- จังหวะ: {n['rhythm']}", "",
          f"## DNA ความสนุกของเรื่องนี้ (สกัดจากตอน 1–{p.early_n})", ""]
    for x in d["dna"]:
        ex = "; ".join(f"ตอน {e['chapter']}: {e['what_th']}" for e in x["examples"])
        L += [f"**{x['code']} {x['name']}** — {x['how_th']}", f"  ตัวอย่าง: {ex}", ""]
    L += ["## คลังฮุกท้ายตอน (หมุนเวียน ห้ามรหัสเดียวกันเกิน 2 ตอนติด)", "",
          "| รหัส | แบบ | ทำอย่างไร | ตัวอย่างจากต้นเรื่อง | ใช้เมื่อ |", "|---|---|---|---|---|"]
    L += [f"| {h['code']} | {h['name']} | {h['how_th']} | ตอน {h['example']['chapter']}: {h['example']['what_th']} | {h['use_when']} |"
          for h in d["hooks"]]
    if d["running_gags"]:
        L += ["", "## มุกประจำเรื่อง (เรียกกลับมาใช้ในช่วงแผ่วได้)"]
        L += [f"- **{g['gag']}** (เริ่มตอน {g['first_chapter']}): {g['reuse_th']}" for g in d["running_gags"]]
    L += ["", "## แผนที่ช่วงแผ่วและใบสั่งแก้", "",
          "สถิติจากสคริปต์ (เทียบช่วงต้นเรื่อง, 1.0 = เท่าช่วงต้น):", "",
          "| ตอน | บทพูด | ปิดท้ายมีแรงดึง | โน้ตนักเขียน | ชื่อตอนซ้ำ |", "|---|---|---|---|---|"]
    L += [f"| {s['from']}–{s['to']} | {s['dq_vs_early']}x | {s['punch_vs_early']}x | {s['author_notes']} | {', '.join(s['title_repeats']) or '-'} |"
          for s in p.segments]
    for z in d["zones"]:
        L += ["", f"### ตอน {z['range']}", f"- **อาการ:** {z['symptom']}", f"- **สาเหตุ:** {z['cause']}",
              "- **ใบสั่งแก้:**"]
        L += [f"  {i}. {s}" for i, s in enumerate(z["prescription"], 1)]
        L += [f"- **ใช้ DNA:** {', '.join(z['use_dna'])} · **หมุนฮุก:** {', '.join(z['rotate_hooks'])}",
              f"- **ห้าม:** {z['avoid']}"]
    L += ["", "## คำเสี่ยงและวิธีแก้", "", "| รายการ | ตอน | วิธีแก้ | คำ/ภาพที่ใช้แทน |", "|---|---|---|---|"]
    L += [f"| {r['item']} | {r['chapters']} | {r['action']} | {r['replacement_th']} |" for r in d["risk_edits"]]
    L += ["", "## เก็บกวาดไฟล์"] + _list(d["cleanup"])
    if p.note_chapters:
        L.append(f"- ตอนที่มีโน้ตนักเขียน ({len(p.note_chapters)} ตอน): {', '.join(map(str, p.note_chapters))}")
    L += ["", "## ตัด / รวมตอน"]
    L += [f"- **{c['range']}:** {c['action']} — {c['reason']}" for c in d["cut_merge"]] or ["- ไม่มี"]
    L += ["", "## จุดติดเหรียญ", d["paywall_advice"], "", "## ข้อจำกัด", d["limitations"], ""]
    return "\n".join(L)
