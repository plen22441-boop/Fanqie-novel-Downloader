"""ดึงข้อมูลนิยายจากลิงก์ Fanqie (fanqienovel.com) สำหรับ QC

สิ่งที่หน้าเว็บ Fanqie ให้โดยไม่ต้องล็อกอิน:
- ข้อมูลเรื่อง: ชื่อ ผู้เขียน คำโปรย หมวด ยอดอ่าน จำนวนคำ สถานะจบ
- รายชื่อตอนทั้งหมด พร้อมเวลาที่ลงแต่ละตอน
- เนื้อหาเต็มเฉพาะ ~10 ตอนแรก ตอนหลังจากนั้นได้แค่ย่อหน้าต้นๆ (ตัวอย่าง)

เนื้อหาบนเว็บเข้ารหัสตัวอักษรที่ใช้บ่อยเป็นรหัสส่วนตัว (U+E3E8–U+E55B)
ไฟล์ fanqie_font_map.json คือตารางถอดรหัส ตัวที่ยังไม่รู้จักจะแสดงเป็น □
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field

import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
PUA_LO, PUA_HI = 0xE3E8, 0xE55B
MAP_PATH = os.path.join(os.path.dirname(__file__), "fanqie_font_map.json")


def _load_map() -> dict[str, str]:
    with open(MAP_PATH, encoding="utf-8") as f:
        return {chr(int(k, 16)): v for k, v in json.load(f).items()}


FONT_MAP = _load_map()


def decode(text: str) -> tuple[str, int]:
    """ถอดรหัสตัวอักษร คืนค่า (ข้อความ, จำนวนตัวที่ถอดไม่ได้)"""
    unknown = 0
    out = []
    for ch in text:
        if PUA_LO <= ord(ch) <= PUA_HI:
            v = FONT_MAP.get(ch)
            if v is None:
                unknown += 1
                v = "□"
            out.append(v)
        else:
            out.append(ch)
    return "".join(out), unknown


def extract_book_id(link: str) -> str:
    m = re.search(r"(?:page/|book_id=|bookId=)(\d{10,})", link) or re.search(r"(\d{15,})", link)
    if not m:
        raise ValueError("ไม่พบรหัสหนังสือในลิงก์ (ตัวอย่างลิงก์: https://fanqienovel.com/page/7624469403525975064)")
    return m.group(1)


def _initial_state(html: str) -> dict:
    key = "__INITIAL_STATE__="
    i = html.find(key)
    if i < 0:
        raise RuntimeError("หน้าเว็บ Fanqie ไม่มีข้อมูลที่คาดไว้ (อาจโดนกันบอทหรือหน้าเว็บเปลี่ยน)")
    obj, _ = json.JSONDecoder().raw_decode(html.replace(":undefined", ":null"), i + len(key))
    return obj


def _paragraphs(content_html: str) -> list[str]:
    paras = re.findall(r"<p[^>]*>(.*?)</p>", content_html, re.S)
    if not paras:
        paras = content_html.split("\n")
    return [t for t in (re.sub(r"<[^>]+>", "", p).strip() for p in paras) if t]


@dataclass
class Chapter:
    order: int
    title: str
    item_id: str
    published: int  # unix time
    text: str = ""
    full: bool = False


@dataclass
class FanqieBook:
    book_id: str
    title: str
    author: str
    abstract: str
    tags: list[str]
    read_count: int
    word_count: int
    finished: bool
    chapters: list[Chapter] = field(default_factory=list)
    unknown_chars: int = 0


class FanqieClient:
    def __init__(self, delay: float = 1.0, session: requests.Session | None = None):
        self.s = session or requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
        self.delay = delay

    def _get(self, url: str) -> str:
        r = self.s.get(url, timeout=30)
        r.raise_for_status()
        return r.text

    def book(self, link_or_id: str) -> FanqieBook:
        bid = link_or_id if link_or_id.isdigit() else extract_book_id(link_or_id)
        p = _initial_state(self._get(f"https://fanqienovel.com/page/{bid}")).get("page") or {}
        if not p.get("bookName"):
            raise RuntimeError("ไม่พบหนังสือเล่มนี้บน Fanqie (ลิงก์ผิด หรือหนังสือถูกถอด)")
        tags = [c.get("Name", "") for c in json.loads(p.get("categoryV2") or "[]") if c.get("Name")]
        chapters = []
        for vol in p.get("chapterListWithVolume") or []:
            for c in vol:
                chapters.append(Chapter(
                    order=len(chapters) + 1, title=c.get("title", ""), item_id=str(c.get("itemId")),
                    published=int(c.get("firstPassTime") or 0)))
        return FanqieBook(
            book_id=bid, title=p.get("bookName", ""), author=p.get("author", ""),
            abstract=p.get("abstract", ""), tags=tags,
            read_count=int(p.get("readCount") or 0), word_count=int(p.get("wordNumber") or 0),
            finished=str(p.get("creationStatus")) == "0", chapters=chapters)

    def chapter_text(self, ch: Chapter) -> tuple[str, bool, int]:
        """คืนค่า (ข้อความ, ได้เต็มตอนไหม, จำนวนตัวที่ถอดไม่ได้)"""
        st = _initial_state(self._get(f"https://fanqienovel.com/reader/{ch.item_id}"))
        cd = (st.get("reader") or {}).get("chapterData") or {}
        text, unknown = decode("\n".join(_paragraphs(cd.get("content", ""))))
        full = not cd.get("isChapterLock")
        return text, full, unknown

    def fetch_samples(self, book: FanqieBook, orders: list[int], progress=None) -> FanqieBook:
        """ดึงเนื้อหาตอนตามลำดับที่ระบุ (นับจาก 1) และใส่ลงใน book.chapters"""
        by_order = {c.order: c for c in book.chapters}
        todo = [o for o in orders if o in by_order]
        for n, o in enumerate(todo, 1):
            ch = by_order[o]
            try:
                ch.text, ch.full, unk = self.chapter_text(ch)
                book.unknown_chars += unk
            except Exception as e:  # ตอนไหนดึงไม่ได้ก็ข้ามไป
                ch.text, ch.full = f"(ดึงตอนนี้ไม่ได้: {e})", False
            if progress:
                progress(n, len(todo))
            time.sleep(self.delay)
        return book
