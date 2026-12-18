"""ดึงข้อมูลอันดับจากเว็บอ่านนิยายไทย เพื่อให้ AI เทียบว่าตลาดตอนนี้ชอบแนวไหน

- My Novel (mynovel.co): หน้า /rankings มีข้อมูลเรื่องฝังอยู่ในหน้า (ชื่อ แนว แท็ก ยอดวิว ตอน)
- Enjoy Book (enjoybook.co): ดู enjoybook.py

ทุกเว็บคืนค่าเป็นรายการ Book แบบเดียวกัน แล้ว summarize() สรุปเป็นข้อความสั้นๆ
"""

from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import dataclass, field

import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


@dataclass
class Book:
    site: str
    board: str        # เช่น "อ่านเยอะ · เดือนนี้"
    rank: int
    title: str
    genres: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    views: int | None = None
    chapters: int | None = None
    finished: bool | None = None


@dataclass
class Snapshot:
    site: str
    books: list[Book]
    errors: list[str]
    fetched_at: float


# ---------------- My Novel ----------------

MYNOVEL_BOARDS = {"views": "อ่านเยอะ", "sales": "ขายดี", "follows": "ติดตามพุ่ง", "new": "มาใหม่มาแรง"}
MYNOVEL_PERIODS = {"weekly": "สัปดาห์นี้", "monthly": "เดือนนี้"}
MYNOVEL_GENRE_TH = {
    "transmigration": "ทะลุมิติ", "reincarnation": "เกิดใหม่", "historical": "ย้อนยุค",
    "strong_female_lead": "นางเอกแกร่ง", "romance": "โรแมนติก", "system": "ระบบ",
    "farming": "เกษตรกรรม/ทำนา", "rural_life": "ชีวิตชนบท", "revenge": "แก้แค้น",
    "magical_space": "มิติวิเศษ", "family": "ครอบครัว", "fantasy": "แฟนตาซี",
    "martial_arts": "กำลังภายใน", "xianxia": "เซียน", "comedy": "ตลก", "drama": "ดราม่า",
    "urban_life": "ชีวิตคนเมือง", "live_stream": "ไลฟ์สตรีม", "entertainment": "วงการบันเทิง",
    "no_romance": "ไม่มีคู่รัก", "rags_to_riches": "สร้างเนื้อสร้างตัว", "slice_of_life": "ชีวิตประจำวัน",
    "kingdom_building": "สร้างบ้านสร้างเมือง", "apocalypse": "วันสิ้นโลก", "action": "แอ็คชั่น",
    "adventure": "ผจญภัย", "supernatural": "เหนือธรรมชาติ", "smart_protagonist": "ตัวเอกฉลาด",
    "business": "ธุรกิจ", "cute_baby": "เด็กน่ารัก", "horror": "สยองขวัญ",
    "military": "ทหาร", "heartwarming": "อบอุ่นหัวใจ", "medical": "การแพทย์",
    "game_elements": "เกม", "school_life": "ชีวิตในโรงเรียน", "mystery": "สืบสวน",
}


def _norm_tag(t: str) -> str:
    return t.replace("#", "").replace(" ", "").strip()


def _embedded_books(html: str) -> list[dict]:
    s = html.replace('\\"', '"').replace("\\\\", "\\")
    dec, out, i, seen = json.JSONDecoder(), [], 0, set()
    while True:
        i = s.find('{"bookName":', i)
        if i < 0:
            return out
        try:
            obj, i = dec.raw_decode(s, i)
        except ValueError:
            i += 12
            continue
        if obj.get("bookId") not in seen and obj.get("category", "novel") == "novel":
            seen.add(obj.get("bookId"))
            out.append(obj)


def fetch_mynovel(session: requests.Session | None = None, delay: float = 0.8) -> Snapshot:
    s = session or requests.Session()
    s.headers.setdefault("User-Agent", UA)
    books, errors = [], []
    for board, bname in MYNOVEL_BOARDS.items():
        for period, pname in MYNOVEL_PERIODS.items():
            url = f"https://mynovel.co/rankings?board={board}&period={period}"
            try:
                r = s.get(url, timeout=30)
                r.raise_for_status()
                items = _embedded_books(r.text)
                if not items:
                    errors.append(f"{bname}·{pname}: หน้าเว็บไม่มีรายการเรื่อง (โครงสร้างเว็บอาจเปลี่ยน)")
                for k, o in enumerate(items[:20], 1):
                    books.append(Book(
                        site="My Novel", board=f"{bname} · {pname}", rank=k, title=o.get("bookName", ""),
                        genres=[MYNOVEL_GENRE_TH.get(g, g) for g in o.get("bookTypes") or []],
                        tags=[_norm_tag(t) for t in o.get("bookTags") or [] if _norm_tag(t)], views=o.get("bookViews"),
                        chapters=o.get("totalChapters"), finished=o.get("isFinished")))
            except Exception as e:
                errors.append(f"{bname}·{pname}: {e}")
            time.sleep(delay)
    return Snapshot("My Novel", books, errors, time.time())


# ---------------- Enjoy Book ----------------
# หน้า https://www.enjoybook.co/ranking โหลดรายการจาก API ของเว็บเอง (apiweb.enjoybook.co)

ENJOYBOOK_API = "https://apiweb.enjoybook.co/books/ranks/{period}?limit={limit}&page=1"
ENJOYBOOK_PERIODS = {"week": "สัปดาห์นี้", "month": "เดือนนี้"}


def fetch_enjoybook(session: requests.Session | None = None, limit: int = 30, delay: float = 0.8) -> Snapshot:
    s = session or requests.Session()
    s.headers.setdefault("User-Agent", UA)
    books, errors = [], []
    for period, pname in ENJOYBOOK_PERIODS.items():
        try:
            r = s.get(ENJOYBOOK_API.format(period=period, limit=limit), timeout=30,
                      headers={"Origin": "https://www.enjoybook.co", "Referer": "https://www.enjoybook.co/ranking"})
            r.raise_for_status()
            items = (r.json().get("data") or {}).get("books") or []
            if not items:
                errors.append(f"อันดับ{pname}: ไม่มีรายการเรื่อง")
            for o in items:
                if o.get("content_type", "novel") != "novel":
                    continue
                books.append(Book(
                    site="Enjoy Book", board=f"อันดับ · {pname}", rank=int(o.get("rank") or 0),
                    title=(o.get("name") or "").strip(),
                    tags=[_norm_tag(t) for t in o.get("tag") or [] if _norm_tag(t)],
                    views=o.get("view"), chapters=o.get("chapter"), finished=o.get("end") == "end"))
        except Exception as e:
            errors.append(f"อันดับ{pname}: {e}")
        time.sleep(delay)
    return Snapshot("Enjoy Book", books, errors, time.time())


SITES = {"My Novel": fetch_mynovel, "Enjoy Book": fetch_enjoybook}


# ---------------- สรุปให้ AI อ่าน ----------------

# แท็กที่บอกแค่ว่าเป็นนิยายแปล/ชื่อเว็บ ไม่ได้บอกแนว
NOISE_TAGS = {"enjoybook", "onlybook", "นิยายแปล", "นิยายจีน", "นิยายแปลจีน", "นิยายจีนแปล", "mynovel"}


def summarize(snaps: list[Snapshot], top_titles: int = 25) -> str:
    out = []
    for snap in snaps:
        if not snap.books:
            out.append(f"## {snap.site}: ดึงข้อมูลไม่ได้ ({'; '.join(snap.errors[:3])})")
            continue
        uniq: dict[str, Book] = {}
        appear: Counter = Counter()
        best: dict[str, int] = {}
        for b in snap.books:
            appear[b.title] += 1
            best[b.title] = min(best.get(b.title, 999), b.rank)
            uniq.setdefault(b.title, b)
        genre_c, tag_c = Counter(), Counter()
        for t, b in uniq.items():
            w = appear[t]  # เรื่องที่ติดหลายอันดับมีน้ำหนักมากกว่า
            genre_c.update({g: w for g in b.genres})
            tag_c.update({g: w for g in b.tags if g.lower() not in NOISE_TAGS})
        out.append(f"## {snap.site} ({len(uniq)} เรื่องจาก {len({b.board for b in snap.books})} หน้าอันดับ)")
        if genre_c:
            out.append("แนวที่พบบ่อยในอันดับ: " + ", ".join(f"{g}({n})" for g, n in genre_c.most_common(15)))
        if tag_c:
            out.append("แท็กที่พบบ่อย: " + ", ".join(f"{g}({n})" for g, n in tag_c.most_common(25)))
        chs = sorted(b.chapters for b in uniq.values() if b.chapters)
        if chs:
            out.append(f"จำนวนตอนของเรื่องที่ติดอันดับ: ต่ำสุด {chs[0]}, กลาง {chs[len(chs) // 2]}, สูงสุด {chs[-1]}")
        out.append("เรื่องที่ติดอันดับหลายหน้าที่สุด:")
        ranked = sorted(appear, key=lambda t: (-appear[t], best[t]))[:top_titles]
        for t in ranked:
            b, n = uniq[t], appear[t]
            out.append(f"- {t} | แนว/แท็ก: {', '.join((b.genres or b.tags)[:5]) or '-'} | ติด {n} หน้า"
                       + (f" | ยอดวิวรวม {b.views}" if b.views is not None else ""))
        if snap.errors:
            out.append("หมายเหตุ: บางหน้าดึงไม่ได้ — " + "; ".join(snap.errors[:3]))
        out.append("")
    return "\n".join(out)
