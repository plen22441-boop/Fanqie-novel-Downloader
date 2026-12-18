"""แปลงรายงาน JSON เป็น Markdown (ไว้ดาวน์โหลด/คัดลอก)"""

from __future__ import annotations


def to_markdown(title: str, r: dict, notes: list[str] | None = None) -> str:
    L = [f"# {title}", "",
         f"**คะแนนรวม {r['overall_score']:.1f}/10 — {r['verdict']}**", "", r["one_line"], "",
         "## พล็อตย่อ", r["synopsis_th"], "",
         f"แนว: {', '.join(r['genres_th'])}", "",
         f"## บทเปิด ({r['hook']['score']:.1f}/10)", r["hook"]["comment"], "",
         f"## ฝีมือเขียน ({r['writing_quality']['score']:.1f}/10)", r["writing_quality"]["comment"], "",
         "## จุดแข็ง", *[f"- {s}" for s in r["strengths"]], "",
         "## จุดแบน / ช่วงที่แผ่ว",
         *[f"- **{f['where']}** ({f['severity']}): {f['issue']}" for f in r["flat_points"]], "",
         "## ความเข้ากับตลาด"]
    for m in r["market_fit"]:
        L.append(f"- **{m['site']}: {m['score']:.1f}/10** — {m['reason']}")
        if m["similar_ranked_titles"]:
            L.append(f"  - เรื่องในอันดับที่แนวใกล้กัน: {'; '.join(m['similar_ranked_titles'])}")
    L += ["", "## ความเสี่ยง", *[f"- {s}" for s in r["risks"]], "",
          "## ข้อแนะนำ", *[f"- {s}" for s in r["recommendations"]], "",
          "## ชื่อเรื่องภาษาไทยที่แนะนำ", *[f"- {s}" for s in r["thai_title_ideas"]], "",
          "## ข้อจำกัดของการประเมิน", r["limitations"]]
    if notes:
        L += ["", *[f"- {n}" for n in notes]]
    return "\n".join(L) + "\n"
