#!/usr/bin/env python3
"""Per-window chapter statistics for the novel-polish prompt (docs/novel-polish-prompt.md).

Usage:
    python3 scripts/chapter_stats.py NOVEL.txt [--windows 20] [--out stats.md]

Input: a text file where each chapter starts with a heading line such as
"第12章 标题" (the format written by download_novel.py). Any heading matching
^第<number>章 is accepted (Arabic or Chinese numerals).

Output: Markdown tables to paste into the prompt as "ไฟล์สถิติ":
  1. structure check (missing / duplicate / out-of-order chapter numbers)
  2. per-window ratios relative to the first window (1.0 = same as the opening)
     - dq     : share of characters inside quoted dialogue
     - punchy : share of chapters whose last paragraph pulls (dialogue, ?/!, or short line)
     - notes  : count of suspected author notes / vote requests
     - titles : 2-character title fragments repeated 3+ times in the window
  3. risky-word counts with chapter numbers
Everything is computed from the text; nothing is guessed.
"""
import argparse, re, sys
from collections import Counter, defaultdict

CN = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
HEAD = re.compile(r"^\s*第\s*([0-9]+|[零一二三四五六七八九十百千两]+)\s*章[\s:：、.\-—]*(.*)$")
QUOTE = re.compile(r"“[^”]*”|「[^」]*」|\"[^\"]*\"|『[^』]*』")
NOTE = re.compile(r"作者|求票|月票|推荐票|催更|求订阅|求收藏|求打赏|书友|读者大大|PS[:：]|ps[:：]|感谢.{0,12}(打赏|月票|推荐)")
RISK = ["屎", "自杀", "剥皮", "竹签", "批斗", "强奸", "强暴", "乱伦", "毒品", "吸毒", "血肉模糊", "尸体", "砍", "杀人", "上吊", "跳河", "堕胎", "嫖"]


def cn_to_int(s):
    if s.isdigit():
        return int(s)
    s = s.replace("两", "二")
    total, cur = 0, 0
    for ch in s:
        if ch in CN:
            cur = CN[ch]
        elif ch == "十":
            total += (cur or 1) * 10; cur = 0
        elif ch == "百":
            total += (cur or 1) * 100; cur = 0
        elif ch == "千":
            total += (cur or 1) * 1000; cur = 0
    return total + cur


def split_chapters(text):
    chapters, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m and len(line.strip()) < 80:
            if cur: chapters.append(cur)
            cur = {"num": cn_to_int(m.group(1)), "title": m.group(2).strip(), "lines": []}
        elif cur is not None:
            cur["lines"].append(line)
    if cur: chapters.append(cur)
    return chapters


def chapter_metrics(ch):
    paras = [l.strip() for l in ch["lines"] if l.strip()]
    body = "\n".join(paras)
    n = max(len(body), 1)
    dq = sum(len(x) for x in QUOTE.findall(body)) / n
    last = paras[-1] if paras else ""
    punchy = bool(last) and (last[0] in "“「\"『" or last[-1] in "？！?!…" or last.endswith(("”", "」")) or len(last) <= 25)
    notes = sum(1 for p in paras if NOTE.search(p))
    return {"len": len(body), "dq": dq, "punchy": punchy, "notes": notes, "body": body}


def frag_repeats(titles):
    c = Counter()
    for t in titles:
        t = re.sub(r"[\W_\d]+", "", t)
        c.update({t[i:i + 2] for i in range(len(t) - 1)})
    return sorted([(k, v) for k, v in c.items() if v >= 3], key=lambda x: -x[1])[:4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("--windows", type=int, default=20); ap.add_argument("--out")
    a = ap.parse_args()
    chs = split_chapters(open(a.file, encoding="utf-8", errors="ignore").read())
    if not chs:
        sys.exit("ไม่พบหัวตอนรูปแบบ 第N章")
    out = []
    nums = [c["num"] for c in chs]
    seen, dup = set(), []
    for x in nums:
        (dup.append(x) if x in seen else seen.add(x))
    missing = [i for i in range(min(nums), max(nums) + 1) if i not in seen]
    swapped = [(nums[i], nums[i + 1]) for i in range(len(nums) - 1) if nums[i + 1] < nums[i]]
    out += ["## ตรวจโครงสร้าง", f"- พบ {len(chs)} ตอน เลขตอน {min(nums)}–{max(nums)}",
            f"- ตอนขาด: {missing[:50] or 'ไม่พบ'}", f"- ตอนซ้ำ: {dup[:50] or 'ไม่พบ'}",
            f"- ตอนสลับลำดับ: {swapped[:20] or 'ไม่พบ'}",
            "- หมายเหตุ: เลขตอนเรียงครบไม่ได้แปลว่าเนื้อหาไม่ขาด", ""]
    ms = [chapter_metrics(c) for c in chs]
    size = max(len(chs) // a.windows, 1)
    wins = [(i, min(i + size, len(chs))) for i in range(0, len(chs), size)]
    if len(wins) > 1 and wins[-1][1] - wins[-1][0] < size // 2:
        wins[-2] = (wins[-2][0], wins[-1][1]); wins.pop()
    def agg(lo, hi):
        sl = ms[lo:hi]
        return (sum(m["dq"] for m in sl) / len(sl), sum(m["punchy"] for m in sl) / len(sl),
                sum(m["notes"] > 0 for m in sl), sum(m["len"] for m in sl) / len(sl))
    base = agg(*wins[0])
    out += ["## สถิติรายช่วง (เทียบช่วงแรก 1.0 = เท่าช่วงต้นเรื่อง)", "",
            "| ตอน | บทพูด (dq) | ปิดท้ายมีแรงดึง (punchy) | ตอนที่มีโน้ตนักเขียน | ความยาวเฉลี่ย (ตัวอักษร) | ชื่อตอนซ้ำ |", "|---|---|---|---|---|---|"]
    for lo, hi in wins:
        dq, pu, nt, ln = agg(lo, hi)
        f = lambda v, b: "-" if b == 0 else f"{v / b:.2f}x"
        rep = ", ".join(f"{k}×{v}" for k, v in frag_repeats([c["title"] for c in chs[lo:hi]])) or "-"
        out.append(f"| {chs[lo]['num']}–{chs[hi-1]['num']} | {f(dq, base[0])} | {f(pu, base[1])} | {nt} | {ln:.0f} | {rep} |")
    notes_ch = [chs[i]["num"] for i, m in enumerate(ms) if m["notes"] > 0]
    out += ["", f"ตอนที่ตรวจพบข้อความคล้ายโน้ตนักเขียน/ขอโหวต ({len(notes_ch)} ตอน): {notes_ch[:60]} (ต้องตรวจจากต้นฉบับก่อนลบ)", ""]
    risk = defaultdict(list)
    for c, m in zip(chs, ms):
        for w in RISK:
            k = m["body"].count(w)
            if k: risk[w].append((c["num"], k))
    out += ["## คำเสี่ยงที่ตรวจพบ", "", "| คำ | จำนวนรวม | ตอน |", "|---|---|---|"]
    for w, v in sorted(risk.items(), key=lambda x: -sum(k for _, k in x[1])):
        out.append(f"| {w} | {sum(k for _, k in v)} | {', '.join(str(n) for n, _ in v[:15])}{' …' if len(v) > 15 else ''} |")
    if not risk: out.append("| - | 0 | - |")
    out += ["", "> นิยามตัวชี้วัด: dq = สัดส่วนตัวอักษรในเครื่องหมายคำพูด; punchy = สัดส่วนตอนที่ย่อหน้าสุดท้ายเป็นบทพูด ลงท้ายด้วย ?!… หรือสั้นไม่เกิน 25 ตัวอักษร; ค่าเป็นตัวช่วยชี้จุด ไม่ใช่คำตัดสิน"]
    txt = "\n".join(out) + "\n"
    (open(a.out, "w", encoding="utf-8").write(txt) if a.out else print(txt))

if __name__ == "__main__":
    main()
