"""รวมข้อมูลนิยาย (จากไฟล์ txt หรือจากลิงก์ Fanqie) ให้เป็นรูปแบบเดียวกัน
แล้วเลือกตอนตัวอย่างไปให้ AI อ่าน

ไม่ส่งทั้งเรื่อง (เรื่องละล้านกว่าตัวอักษร แพงและช้าเกินไป) แต่ส่ง:
- 3 ตอนแรกเต็มตอน (บทเปิดสำคัญที่สุด)
- ต้นตอนของตอนที่กระจายตลอดเรื่อง เพื่อดูว่าช่วงไหนแผ่ว
- ต้นตอนของตอนสุดท้าย
- ชื่อตอนตลอดเรื่อง (สุ่มให้เหลือไม่เกิน ~150 บรรทัด)
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone

# หัวตอน: "第12章 ชื่อ", "第12章ชื่อ" หรือ "第十二章 ชื่อ" (เลขจีนต้องมีเว้นวรรคหรือจบบรรทัด
# กันไม่ให้จับประโยคอย่าง "第一章的内容" เป็นหัวตอน) และต้องไม่ยาวเกิน 60 ตัว
CH_RE = re.compile(
    r"\n((?:第[\d零一二三四五六七八九十百千两]+卷[ \t\u3000]*)?"  # ไฟล์ Zongheng: "第一卷 第1章 ..."
    r"第\s*(?:\d+\s*章[^\n]{0,60}|[零一二三四五六七八九十百千两]+\s*章(?:[ \t\u3000][^\n]{0,60})?)"
    r"|番外[^\n。，！？]{0,30})[ \t]*\n")
FULL_CHAPTERS = 3
MID_POINTS = (0.08, 0.18, 0.3, 0.42, 0.55, 0.68, 0.8, 0.9)
MID_CHARS = 1500
END_CHARS = 1200
MAX_TITLE_LINES = 150


@dataclass
class Novel:
    title: str
    source: str  # "file" หรือ "fanqie"
    author: str = ""
    abstract: str = ""
    tags: list[str] = field(default_factory=list)
    read_count: int | None = None
    word_count: int | None = None
    finished: bool | None = None
    titles: list[str] = field(default_factory=list)  # ชื่อตอนทุกตอน
    dates: list[str] = field(default_factory=list)   # วันที่ลงแต่ละตอน (YYYY-MM-DD) ถ้ามี
    texts: dict[int, str] = field(default_factory=dict)  # ลำดับตอน(นับจาก 0) -> เนื้อหาที่มี
    full: set[int] = field(default_factory=set)  # ตอนที่มีเนื้อหาเต็ม
    lengths: list[int] = field(default_factory=list)  # ความยาวแต่ละตอน (เฉพาะไฟล์)
    notes: list[str] = field(default_factory=list)


def sample_orders(n: int) -> list[int]:
    """ตอนที่จะใช้เป็นตัวอย่าง (นับจาก 0)"""
    picks = list(range(min(FULL_CHAPTERS, n)))
    for p in MID_POINTS:
        k = int(n * p)
        if k >= FULL_CHAPTERS and k not in picks:
            picks.append(k)
    if n - 1 not in picks and n > FULL_CHAPTERS:
        picks.append(n - 1)
    return picks


def _meta(src: str, key: str) -> str:
    m = re.search(rf"{key}：\s*(.*)", src)
    return m.group(1).strip() if m else ""


def _num(s: str) -> int | None:
    m = re.search(r"([\d.]+)\s*万", s)
    if m:
        return int(float(m.group(1)) * 10000)
    m = re.search(r"\d+", s.replace(",", ""))
    return int(m.group(0)) if m else None


def from_text(raw: str, filename: str = "") -> Novel:
    """อ่านไฟล์ txt ที่ดาวน์โหลดมา (รองรับหัวไฟล์แบบ 书籍信息 และไฟล์ที่มีแค่ 第X章)"""
    src = raw.replace("\r\n", "\n").replace("\r", "\n")
    parts = CH_RE.split("\n" + src)
    head, heads, bodies = parts[0], parts[1::2], parts[2::2]
    if not heads:
        raise ValueError("ไม่พบหัวตอนแบบ “第1章” ในไฟล์ ระบบแบ่งตอนไม่ได้")
    title = _meta(head, "书名") or re.sub(r"\.txt$", "", filename) or "ไม่ทราบชื่อ"
    abstract = ""
    m = re.search(r"【简介】\s*(.*?)(?:\n[—\-=]{8,}|\Z)", head, re.S)
    if m:
        abstract = m.group(1).strip()
    nv = Novel(
        title=title, source="file", author=_meta(head, "作者"), abstract=abstract,
        read_count=_num(_meta(head, "阅读量")), word_count=_num(_meta(head, "字数")),
        finished=("完结" in _meta(head, "连载状态")) if _meta(head, "连载状态") else None,
    )
    tag_line = re.search(r"[【「]([^】」]*\+[^】」]*)[】」]", abstract)
    if tag_line:
        nv.tags = [t.strip() for t in tag_line.group(1).split("+") if t.strip()]
    for i, (h, b) in enumerate(zip(heads, bodies)):
        d = re.search(r"章节更新时间：(\d{4}-\d\d-\d\d)", b)
        if d:
            nv.dates.append(d.group(1))
        body = re.sub(r"章节更新时间：.*\n?", "", b)
        body = re.sub(r"\n\s*\n+", "\n", body).strip()
        nv.titles.append(h.strip())
        nv.lengths.append(len(re.sub(r"\s", "", body)))
        nv.texts[i] = body
        nv.full.add(i)
    return nv


def from_fanqie(book, client, progress=None) -> Novel:
    """ใช้ข้อมูลจาก FanqieClient (ดู fanqie.py)"""
    n = len(book.chapters)
    orders = sample_orders(n)
    client.fetch_samples(book, [o + 1 for o in orders], progress=progress)
    nv = Novel(
        title=book.title, source="fanqie", author=book.author, abstract=book.abstract,
        tags=book.tags, read_count=book.read_count, word_count=book.word_count,
        finished=book.finished,
        titles=[c.title for c in book.chapters],
        dates=[datetime.fromtimestamp(c.published, timezone.utc).strftime("%Y-%m-%d")
               for c in book.chapters if c.published],
    )
    for c in book.chapters:
        if c.text:
            nv.texts[c.order - 1] = c.text
            if c.full:
                nv.full.add(c.order - 1)
    locked = [o for o in orders if o in nv.texts and o not in nv.full]
    if locked:
        nv.notes.append(
            f"ตอนที่ {', '.join(str(o + 1) for o in locked)} บนเว็บ Fanqie ต้องล็อกอินถึงจะอ่านเต็มได้ "
            "จึงได้แค่ย่อหน้าต้นตอน")
    if book.unknown_chars:
        nv.notes.append(f"มีตัวอักษร {book.unknown_chars} ตัวที่ถอดรหัสไม่ได้ แสดงเป็น □")
    return nv


def stats(nv: Novel) -> dict:
    s: dict = {"chapters": len(nv.titles)}
    if nv.lengths:
        s["avg_chapter_chars"] = round(statistics.mean(nv.lengths))
    if nv.dates:
        ds = sorted(nv.dates)
        s["first_date"], s["last_date"] = ds[0], ds[-1]
        s["distinct_days"] = len(set(ds))
        span = (datetime.fromisoformat(ds[-1]) - datetime.fromisoformat(ds[0])).days + 1
        s["span_days"] = span
        # ลงเกือบทั้งเรื่องในไม่กี่วัน = ไม่ได้ทยอยลง อาจเป็นงานย้ายมาหรือใช้ AI ช่วยเขียน
        s["bulk_upload"] = len(nv.titles) >= 100 and span <= 7
    return s


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "……(ตัดเหลือแค่ต้นตอน)"


def build_excerpt(nv: Novel) -> str:
    """ข้อความที่จะส่งให้ AI อ่าน"""
    n = len(nv.titles)
    st = stats(nv)
    lines = [
        f"ชื่อเรื่อง: {nv.title}",
        f"ผู้เขียน: {nv.author or '-'}",
        f"แหล่งที่มา: {'ไฟล์ที่ผู้ใช้อัปโหลด' if nv.source == 'file' else 'ลิงก์ Fanqie'}",
        f"สถานะ: {'จบแล้ว' if nv.finished else 'ยังไม่จบ' if nv.finished is not None else '-'}",
        f"จำนวนตอน: {n}",
        f"จำนวนตัวอักษร: {nv.word_count or '-'}",
        f"ยอดอ่านบน Fanqie: {nv.read_count if nv.read_count is not None else '-'}",
        f"แท็ก/หมวดจากต้นทาง: {', '.join(nv.tags) or '-'}",
        f"สถิติ: {st}",
        "",
        "คำโปรย:",
        nv.abstract or "-",
        "",
        "ชื่อตอนตลอดเรื่อง (สุ่มเลือก):",
    ]
    step = max(1, n // MAX_TITLE_LINES)
    for i in range(0, n, step):
        lines.append(f"  {nv.titles[i]}")
    if (n - 1) % step:
        lines.append(f"  {nv.titles[-1]}")
    lines.append("")
    for o in sample_orders(n):
        if o not in nv.texts:
            continue
        text = nv.texts[o]
        if o < FULL_CHAPTERS:
            label, body = "เต็มตอน", _cut(text, 6000)
        elif o == n - 1:
            label, body = "ตอนสุดท้าย ต้นตอน", _cut(text, END_CHARS)
        else:
            label, body = f"ช่วง {round(o / n * 100)}% ของเรื่อง ต้นตอน", _cut(text, MID_CHARS)
        if o not in nv.full:
            label += " (เว็บต้นทางให้อ่านแค่ย่อหน้าต้น)"
        lines += [f"===== ตอนที่ {o + 1}: {nv.titles[o]} [{label}] =====", body, ""]
    return "\n".join(lines)
