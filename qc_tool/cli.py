"""ใช้งานแบบพิมพ์คำสั่ง

python -m qc_tool.cli <ลิงก์ Fanqie หรือไฟล์ .txt> [...] [--sites "My Novel,Enjoy Book"] [--out โฟลเดอร์]
python -m qc_tool.cli --market            # ดูสรุปอันดับอย่างเดียว ไม่เรียก Claude
python -m qc_tool.cli เรื่อง.txt --dry-run  # ดูข้อความที่จะส่งให้ Claude โดยไม่เรียกจริง
"""

from __future__ import annotations

import argparse
import json
import os

from qc_tool import analyze, fanqie, market, report, sample


def load(src: str) -> sample.Novel:
    if os.path.isfile(src):
        with open(src, encoding="utf-8-sig", errors="replace") as f:
            return sample.from_text(f.read(), os.path.basename(src))
    client = fanqie.FanqieClient()
    return sample.from_fanqie(client.book(src), client)


def main() -> None:
    ap = argparse.ArgumentParser(description="QC นิยายเทียบกับอันดับ My Novel / Enjoy Book")
    ap.add_argument("sources", nargs="*")
    ap.add_argument("--sites", default=",".join(market.SITES))
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high"])
    ap.add_argument("--out", default="qc_reports")
    ap.add_argument("--market", action="store_true", help="แสดงสรุปอันดับแล้วจบ")
    ap.add_argument("--dry-run", action="store_true", help="แสดงข้อความที่จะส่งให้ Claude แล้วจบ")
    a = ap.parse_args()
    sites = [s.strip() for s in a.sites.split(",") if s.strip()]
    msum = "" if a.dry_run and not a.market else market.summarize([market.SITES[s]() for s in sites])
    if a.market:
        print(msum)
        return
    os.makedirs(a.out, exist_ok=True)
    for src in a.sources:
        nv = load(src)
        excerpt = sample.build_excerpt(nv)
        if a.dry_run:
            print(excerpt)
            continue
        rep, usage = analyze.analyze(excerpt, msum, sites, effort=a.effort)
        base = os.path.join(a.out, "QC_" + "".join(c for c in nv.title if c not in '\\/:*?"<>|')[:40])
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(report.to_markdown(nv.title, rep, nv.notes))
        with open(base + ".json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
        print(f"{nv.title}: {rep['overall_score']:.1f}/10 {rep['verdict']} "
              f"(~${analyze.estimate_cost_usd(usage):.2f}) -> {base}.md")


if __name__ == "__main__":
    main()
