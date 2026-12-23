"""รันจากเทอร์มินัล:
  export OPENAI_API_KEY=sk-...
  python -m qc_tool.gpt_review.cli แปลแล้ว.txt --title "ชื่อเรื่อง" --paywall 51 --model <ชื่อโมเดลของคุณ>
ผลลัพธ์อยู่ในโฟลเดอร์ out/: report.md, annotated.md (เนื้อหา+มาร์กจุดแก้), results.json
ถ้ารันซ้ำ ตอนที่ตรวจแล้วจะข้าม (ใช้ --force เพื่อตรวจใหม่)
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import core


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--title", default="")
    ap.add_argument("--paywall", type=int, help="ตอนแรกที่ติดเหรียญ (เช่น 51) เปิดโหมดไต่ระดับตอน 41-50")
    ap.add_argument("--model", default=os.environ.get("OPENAI_MODEL", ""), help="ชื่อโมเดลใน OpenAI API (หรือตั้ง OPENAI_MODEL)")
    ap.add_argument("--out", default="out")
    ap.add_argument("--only", help="เฉพาะตอน เช่น 41-50 หรือ 3,7,9")
    ap.add_argument("--split", help="regex หัวตอนของคุณเอง (ทั้งบรรทัด)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--print-prompt", type=int, metavar="ตอน", help="พิมพ์ prompt ของตอนนั้นไปวางในแชท ChatGPT (ไม่เรียก API)")
    a = ap.parse_args(argv)

    chapters = core.split_chapters(open(a.file, encoding="utf-8-sig").read(), a.split)
    print(f"พบ {len(chapters)} ตอน", file=sys.stderr)
    if a.print_prompt:
        i = next((k for k, c in enumerate(chapters) if c.no == a.print_prompt), None)
        if i is None:
            sys.exit("ไม่พบตอนนี้")
        print(core.full_prompt(chapters[i], prev_tail=chapters[i - 1].body[-400:] if i else "",
                               next_head=chapters[i + 1].body[:400] if i + 1 < len(chapters) else "", paywall=a.paywall, title=a.title))
        return
    if not a.model:
        sys.exit("ระบุ --model (ชื่อโมเดลที่บัญชี API ของคุณใช้ได้) หรือตั้ง OPENAI_MODEL")
    only = None
    if a.only:
        only = set()
        for part in a.only.split(","):
            lo, _, hi = part.partition("-")
            only |= set(range(int(lo), int(hi or lo) + 1))
    os.makedirs(a.out, exist_ok=True)
    rp = os.path.join(a.out, "results.json")
    done = {} if a.force or not os.path.exists(rp) else json.load(open(rp, encoding="utf-8"))
    save = lambda d: json.dump(d, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    errs = []
    res = core.review_all(chapters, core.make_client(), a.model, a.title, a.paywall, only, done, a.workers,
                          progress=lambda n, t, no: print(f"  [{n}/{t}] ตอน {no}", file=sys.stderr), errors=errs, on_result=save)
    save(res)
    for no, e in errs:
        print(f"  ตอน {no} ไม่สำเร็จ: {e}", file=sys.stderr)
    by = {c.no: c for c in chapters}
    open(os.path.join(a.out, "report.md"), "w", encoding="utf-8").write(core.report_md(chapters, res, a.title, a.paywall))
    open(os.path.join(a.out, "annotated.md"), "w", encoding="utf-8").write(
        "\n\n\n".join(f"# ตอน {k} {by[int(k)].title}\n\n{core.annotate(by[int(k)], res[k])}" for k in sorted(res, key=int) if int(k) in by))
    print(f"เสร็จ → {a.out}/report.md, annotated.md, results.json" + (f" (ตอนที่ล้มเหลว {len(errs)} ตอน รันคำสั่งเดิมซ้ำเพื่อลองใหม่)" if errs else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
