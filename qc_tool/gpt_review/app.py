"""หน้าเว็บ Streamlit:  streamlit run qc_tool/gpt_review/app.py"""
from __future__ import annotations

import json
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from qc_tool.gpt_review import core  # noqa: E402

st.set_page_config(page_title="เช็กความค้างคา (GPT)", page_icon="🔎", layout="wide")
st.title("เช็กความค้างคา / น่าติดตาม (ใช้ GPT)")
st.caption("อัปโหลดเนื้อหาที่แปลไทยแล้ว ระบบให้คะแนนทีละตอน มาร์กจุดที่ต้องแก้ว่าแก้ตรงไหนและแก้ยังไง")

with st.sidebar:
    key = st.text_input("OpenAI API key", type="password", value=os.environ.get("OPENAI_API_KEY", ""))
    model = st.text_input("ชื่อโมเดล", value=os.environ.get("OPENAI_MODEL", ""), help="ชื่อโมเดลที่บัญชี API ของคุณเรียกได้")
    title = st.text_input("ชื่อเรื่อง")
    paywall = st.number_input("ตอนแรกที่ติดเหรียญ (0 = ไม่กำหนด)", 0, 5000, 0) or None
    rng = st.text_input("ตรวจเฉพาะตอน (เว้นว่าง = ทุกตอน)", placeholder="เช่น 41-50")
    workers = st.slider("เรียกพร้อมกัน", 1, 8, 3)
    split = st.text_input("regex หัวตอน (ไม่บังคับ)")

f = st.file_uploader("ไฟล์ .txt / .md ที่แปลแล้ว", type=["txt", "md"])
if f:
    chapters = core.split_chapters(f.getvalue().decode("utf-8-sig", "ignore"), split or None)
    st.write(f"พบ **{len(chapters)}** ตอน" + ("" if len(chapters) > 1 else " (ไม่เจอหัวตอน ถ้าไฟล์มีหลายตอนให้ใส่ regex หัวตอน)"))
    by = {c.no: c for c in chapters}

    with st.expander("ใช้แชท ChatGPT แทน API (ไม่เสียค่า API)"):
        no = st.selectbox("ตอน", [c.no for c in chapters])
        i = next(k for k, c in enumerate(chapters) if c.no == no)
        st.code(core.full_prompt(chapters[i], prev_tail=chapters[i - 1].body[-400:] if i else "",
                                 next_head=chapters[i + 1].body[:400] if i + 1 < len(chapters) else "", paywall=paywall, title=title), language="markdown")

    if st.button("เริ่มตรวจ", type="primary", disabled=not (key and model)):
        only = None
        if rng.strip():
            only = set()
            for part in rng.split(","):
                lo, _, hi = part.strip().partition("-")
                only |= set(range(int(lo), int(hi or lo) + 1))
        bar, errs = st.progress(0.0), []
        st.session_state["res"] = core.review_all(
            chapters, core.make_client(key), model, title, paywall, only, st.session_state.get("res"), workers,
            progress=lambda n, t, no: bar.progress(n / t, text=f"ตอน {no} ({n}/{t})"), errors=errs)
        bar.empty()
        if errs:
            st.warning("ตอนที่ไม่สำเร็จ (กดเริ่มตรวจอีกครั้งเพื่อลองเฉพาะตอนเหล่านี้): " + "; ".join(f"{n}: {e[:80]}" for n, e in errs))

    res = st.session_state.get("res")
    if res:
        st.dataframe([{"ตอน": r["chapter"], "เปิด": r["scores"]["hook_open"], "แรงขับ": r["scores"]["tension"], "ท้ายตอน": r["scores"]["ending_pull"],
                       "อ่านต่อ": r["scores"]["read_on"], "ผล": r["verdict"], "ท้ายตอนแบบ": r["ending_type"],
                       "ต่ำกว่าเกณฑ์ไต่ระดับ": "ใช่" if r["below_ramp"] else ""} for r in (res[k] for k in sorted(res, key=int))], use_container_width=True)
        d1, d2, d3 = st.columns(3)
        d1.download_button("report.md", core.report_md(chapters, res, title, paywall), "report.md")
        d2.download_button("annotated.md", "\n\n\n".join(f"# ตอน {k}\n\n{core.annotate(by[int(k)], res[k])}" for k in sorted(res, key=int) if int(k) in by), "annotated.md")
        d3.download_button("results.json", json.dumps(res, ensure_ascii=False, indent=1), "results.json")
        for k in sorted(res, key=int):
            r = res[k]
            if int(k) not in by:
                continue
            with st.expander(f"ตอน {k} · {r['verdict']} · ท้ายตอน {r['scores']['ending_pull']}/10"):
                st.write(r["summary"])
                st.markdown(core.annotate(by[int(k)], r))
