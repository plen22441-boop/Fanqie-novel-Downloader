"""หน้าเว็บ QC นิยาย (Streamlit)

รัน:  streamlit run qc_tool/app.py
"""

from __future__ import annotations

import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import anthropic  # noqa: E402

from qc_tool import analyze, enhance, fanqie, market, report, sample  # noqa: E402

st.set_page_config(page_title="QC นิยายก่อนลงเว็บ", page_icon="📚", layout="wide")

VERDICT_COLOR = {"แนะนำให้ลงก่อน": "green", "ลงได้ถ้ามีที่ว่าง": "orange", "ไม่แนะนำ": "red"}


@st.cache_data(ttl=3600, show_spinner=False)
def load_market(site: str) -> market.Snapshot:
    return market.SITES[site]()


def setting(name: str) -> str | None:
    """อ่านค่าจาก Secrets ของเว็บที่ deploy หรือตัวแปรแวดล้อม"""
    try:
        v = st.secrets.get(name)
    except Exception:
        v = None
    return v or os.environ.get(name)


def api_key() -> str | None:
    return st.session_state.get("api_key") or setting("ANTHROPIC_API_KEY")


# ---------------- รหัสผ่านเข้าเว็บ ----------------
# ถ้าตั้ง APP_PASSWORD ไว้ ต้องใส่รหัสก่อนใช้ กันคนอื่นที่ได้ลิงก์มาใช้ API key ของเรา
password = setting("APP_PASSWORD")
if password and not st.session_state.get("authed"):
    st.title("QC นิยายก่อนลงเว็บ")
    pw = st.text_input("รหัสผ่าน", type="password")
    if pw:
        if pw == password:
            st.session_state["authed"] = True
            st.rerun()
        st.error("รหัสผ่านไม่ถูกต้อง")
    st.stop()

# ---------------- แถบข้าง ----------------
with st.sidebar:
    tool = st.radio("เครื่องมือ", ["QC นิยาย", "ชุดคำสั่งเสริมแต่ง"],
                    help="QC นิยาย = ประเมินว่าน่าลงไหม · ชุดคำสั่งเสริมแต่ง = ทำ glossary + ใบสั่งแก้ช่วงแผ่ว ให้ทีมแปล")
    st.header("ตั้งค่า")
    if not setting("ANTHROPIC_API_KEY"):
        st.text_input("Claude API key", type="password", key="api_key",
                      help="สร้างได้ที่ console.anthropic.com → API Keys (ถ้าตั้งไว้ใน Secrets ของเว็บแล้ว ไม่ต้องกรอก)")
    effort = st.select_slider("ความละเอียดในการวิเคราะห์", ["low", "medium", "high"], value="medium",
                              format_func={"low": "เร็ว", "medium": "ปกติ", "high": "ละเอียด"}.get)
    if tool == "QC นิยาย":
        sites = st.multiselect("เทียบกับเว็บ", list(market.SITES), default=list(market.SITES))
        st.caption("ค่าใช้จ่ายโดยประมาณเรื่องละ 0.1–0.3 ดอลลาร์ (ขึ้นกับความยาวตัวอย่าง)")
        if st.button("ดึงข้อมูลอันดับใหม่"):
            load_market.clear()
    else:
        st.caption("ค่าใช้จ่ายโดยประมาณเรื่องละ 0.3–0.8 ดอลลาร์ (ดูสถิติอย่างเดียวไม่เสียเงิน)")


def decode_upload(f) -> str | None:
    raw = f.getvalue()
    for enc in ("utf-8-sig", "gb18030", "utf-16"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    st.error(f"{f.name}: อ่านไฟล์ไม่ได้ (รองรับ UTF-8 / GBK)")
    return None


# ---------------- ชุดคำสั่งเสริมแต่ง ----------------
if tool == "ชุดคำสั่งเสริมแต่ง":
    st.title("ชุดคำสั่งเสริมแต่งเฉพาะเรื่อง")
    st.write("อัปโหลดไฟล์ txt ทั้งเรื่อง ระบบจะอ่านทุกตอน หาช่วงที่แผ่วเทียบกับช่วงต้นเรื่อง "
             "แล้วให้ Claude สกัดวิธีเล่าที่ทำให้ตอนแรก ๆ สนุก (DNA ของเรื่อง) มาเขียนเป็นใบสั่งแก้ช่วงที่แผ่ว "
             "พร้อมอภิธานศัพท์ น้ำเสียงตัวละคร คลังฮุกท้ายตอน และคำเสี่ยง ได้ไฟล์ .md ไปแนบคู่กับชุดคำสั่ง QC บรรณาธิการ")
    with st.expander("กฎที่ใส่ไว้ในทุกชุดคำสั่ง"):
        st.markdown(enhance.FIXED_RULES)
    efiles = st.file_uploader("ไฟล์ txt (เลือกได้หลายไฟล์)", type=["txt"], accept_multiple_files=True, key="efiles")
    c1, c2, c3 = st.columns(3)
    target = c1.selectbox("เว็บที่จะลง", ["My Novel", "Enjoy Book"])
    paywall = c2.number_input("ตอนแรกที่ติดเหรียญ (0 = ยังไม่กำหนด)", min_value=0, value=0, step=1)
    stats_only = c3.checkbox("ดูสถิติอย่างเดียว (ฟรี ไม่เรียก AI)")
    if st.button("สร้างชุดคำสั่ง", type="primary"):
        if not efiles:
            st.warning("ยังไม่ได้เลือกไฟล์")
            st.stop()
        if not stats_only and not api_key():
            st.error("ยังไม่มี Claude API key กรอกที่แถบด้านซ้ายก่อน")
            st.stop()
        out = []
        for f in efiles:
            text = decode_upload(f)
            if text is None:
                continue
            try:
                nv = sample.from_text(text, f.name)
            except ValueError as e:
                st.error(f"{f.name}: {e}")
                continue
            prof = enhance.build_profile(nv)
            item = {"nv": nv, "prof": prof, "data": None, "usage": None}
            if not stats_only:
                with st.spinner(f"Claude กำลังอ่าน {nv.title} (ประมาณ 2–5 นาที) ..."):
                    try:
                        item["data"], item["usage"] = enhance.generate(
                            nv, prof, target, paywall or None,
                            client=anthropic.Anthropic(api_key=api_key()), effort=effort)
                    except enhance.EnhanceError as e:
                        st.error(f"{nv.title}: {e}")
            out.append(item)
        st.session_state["enhance"] = (out, target)

    out, tgt = st.session_state.get("enhance") or ([], target)
    for item in out:
        nv, prof, data = item["nv"], item["prof"], item["data"]
        st.divider()
        st.subheader(nv.title)
        st.caption(f"{prof.chapters} ตอน · ใช้ตอน 1–{prof.early_n} เป็นต้นแบบช่วงต้นเรื่อง · "
                   f"โน้ตนักเขียน {len(prof.note_chapters)} ตอน")
        st.markdown("**สถิติทุก 5% ของเรื่อง เทียบช่วงต้นเรื่อง** (ต่ำกว่า 1.0 = แผ่วกว่าช่วงต้น)")
        st.dataframe([{"ตอน": f"{s['from']}–{s['to']}", "บทพูด": s["dq_vs_early"],
                       "ปิดท้ายมีแรงดึง": s["punch_vs_early"], "คะแนนรวม": s["score"],
                       "โน้ตนักเขียน": s["author_notes"], "คำซ้ำในชื่อตอน": ", ".join(s["title_repeats"])}
                      for s in prof.segments], hide_index=True, use_container_width=True)
        if prof.risks:
            st.markdown("**คำเสี่ยงที่พบ:** " + " · ".join(
                f"{w} ×{c} (ตอน {', '.join(map(str, ch))})" for w, c, ch in prof.risks[:12]))
        if data:
            md = enhance.to_markdown(nv, prof, data, tgt)
            st.download_button("ดาวน์โหลดชุดคำสั่ง (.md)", md, file_name=f"ชุดคำสั่ง_{nv.title[:30]}.md",
                               key=f"edl_{id(item)}", type="primary")
            u = item["usage"]
            st.caption(f"ใช้ {u['input_tokens']:,} + {u['output_tokens']:,} token "
                       f"(~${analyze.estimate_cost_usd(u):.2f}) · โมเดล {u['model']}")
            with st.expander("ดูชุดคำสั่งในหน้าเว็บ", expanded=True):
                st.markdown(md)
    st.stop()

st.title("QC นิยายก่อนลงเว็บ")
st.write("วางลิงก์ Fanqie หรืออัปโหลดไฟล์ txt แล้วระบบจะอ่านบทเปิดกับตอนที่สุ่มตลอดเรื่อง "
         "เทียบกับแนวที่กำลังติดอันดับบน My Novel และ Enjoy Book")

tab_link, tab_file = st.tabs(["วางลิงก์ Fanqie", "อัปโหลดไฟล์ txt"])
with tab_link:
    links = st.text_area("ลิงก์ (บรรทัดละ 1 เรื่อง)",
                         placeholder="https://fanqienovel.com/page/7624469403525975064", height=110)
    st.caption("เว็บ Fanqie ให้อ่านเต็มแค่ ~10 ตอนแรก ตอนหลังจากนั้นได้แค่ย่อหน้าต้นตอน "
               "ถ้าอยากให้ดูช่วงกลางเรื่องละเอียด ให้ใช้แบบอัปโหลดไฟล์")
    run_link = st.button("QC จากลิงก์", type="primary", key="run_link")
with tab_file:
    files = st.file_uploader("ไฟล์ txt (เลือกได้หลายไฟล์)", type=["txt"], accept_multiple_files=True)
    run_file = st.button("QC จากไฟล์", type="primary", key="run_file")


def get_novels() -> list[sample.Novel]:
    novels = []
    if run_link:
        client = fanqie.FanqieClient()
        for line in [x.strip() for x in links.splitlines() if x.strip()]:
            with st.status(f"กำลังดึง {line}", expanded=False) as s:
                try:
                    book = client.book(line)
                    s.update(label=f"กำลังดึงตอนตัวอย่างของ {book.title}")
                    bar = st.progress(0.0)
                    nv = sample.from_fanqie(book, client, progress=lambda a, n: bar.progress(a / n))
                    novels.append(nv)
                    s.update(label=f"ดึง {book.title} แล้ว", state="complete")
                except Exception as e:
                    s.update(label=f"ดึง {line} ไม่ได้: {e}", state="error")
    if run_file:
        for f in files or []:
            text = decode_upload(f)
            if text is None:
                continue
            try:
                novels.append(sample.from_text(text, f.name))
            except ValueError as e:
                st.error(f"{f.name}: {e}")
    return novels


if run_link or run_file:
    if not api_key():
        st.error("ยังไม่มี Claude API key กรอกที่แถบด้านซ้ายก่อน")
        st.stop()
    if not sites:
        st.error("เลือกเว็บที่จะเทียบอย่างน้อย 1 เว็บ")
        st.stop()
    novels = get_novels()
    if not novels:
        st.warning("ยังไม่มีนิยายให้ QC")
        st.stop()
    with st.spinner("กำลังดึงข้อมูลอันดับ..."):
        snaps = [load_market(s) for s in sites]
    msum = market.summarize(snaps)
    client = anthropic.Anthropic(api_key=api_key())
    results = []
    for nv in novels:
        with st.spinner(f"Claude กำลังอ่าน {nv.title} ..."):
            try:
                rep, usage = analyze.analyze(sample.build_excerpt(nv), msum, sites, client=client, effort=effort)
                results.append((nv, rep, usage))
            except analyze.AnalysisError as e:
                st.error(f"{nv.title}: {e}")
    st.session_state["results"] = results
    st.session_state["market_summary"] = msum

results = st.session_state.get("results") or []
if results:
    if len(results) > 1:
        st.subheader("เทียบทุกเรื่อง")
        rows = sorted(results, key=lambda x: -x[1]["overall_score"])
        st.dataframe([{
            "อันดับ": i, "เรื่อง": nv.title, "คะแนน": r["overall_score"], "สรุป": r["verdict"],
            "บทเปิด": r["hook"]["score"],
            **{m["site"]: m["score"] for m in r["market_fit"]},
            "ยอดอ่าน Fanqie": nv.read_count, "ตอน": len(nv.titles),
        } for i, (nv, r, _) in enumerate(rows, 1)], hide_index=True, use_container_width=True)

    for nv, r, usage in results:
        st.divider()
        st.subheader(nv.title)
        c1, c2, c3 = st.columns(3)
        c1.metric("คะแนนรวม", f"{r['overall_score']:.1f}/10")
        c2.metric("บทเปิด", f"{r['hook']['score']:.1f}/10")
        c3.metric("ฝีมือเขียน", f"{r['writing_quality']['score']:.1f}/10")
        st.markdown(f":{VERDICT_COLOR.get(r['verdict'], 'gray')}[**{r['verdict']}**] — {r['one_line']}")
        st.write(r["synopsis_th"])
        cols = st.columns(len(r["market_fit"]) or 1)
        for col, m in zip(cols, r["market_fit"]):
            col.metric(f"เข้ากับ {m['site']}", f"{m['score']:.1f}/10")
            col.caption(m["reason"])
        a, b = st.columns(2)
        with a:
            st.markdown("**จุดแข็ง**")
            for s in r["strengths"]:
                st.markdown(f"- {s}")
            st.markdown("**ความเสี่ยง**")
            for s in r["risks"]:
                st.markdown(f"- {s}")
        with b:
            st.markdown("**จุดแบน / ช่วงที่แผ่ว**")
            for f in r["flat_points"]:
                st.markdown(f"- **{f['where']}** ({f['severity']}): {f['issue']}")
            st.markdown("**ข้อแนะนำ**")
            for s in r["recommendations"]:
                st.markdown(f"- {s}")
        st.markdown("**ชื่อเรื่องภาษาไทยที่แนะนำ:** " + " · ".join(r["thai_title_ideas"]))
        with st.expander("รายละเอียดเพิ่มเติม"):
            st.markdown(f"**บทเปิด:** {r['hook']['comment']}")
            st.markdown(f"**ฝีมือเขียน:** {r['writing_quality']['comment']}")
            for m in r["market_fit"]:
                if m["similar_ranked_titles"]:
                    st.markdown(f"**เรื่องใน {m['site']} ที่แนวใกล้กัน:** " + "; ".join(m["similar_ranked_titles"]))
            st.markdown(f"**ข้อจำกัด:** {r['limitations']}")
            for n in nv.notes:
                st.caption(n)
            st.caption(f"ใช้ {usage['input_tokens']:,} + {usage['output_tokens']:,} token "
                       f"(~${analyze.estimate_cost_usd(usage):.2f}) · โมเดล {usage['model']}")
        md = report.to_markdown(nv.title, r, nv.notes)
        st.download_button("ดาวน์โหลดรายงาน (.md)", md, file_name=f"QC_{nv.title[:30]}.md",
                           key=f"dl_{id(r)}")

    with st.expander("ข้อมูลอันดับที่ใช้เทียบ"):
        st.text(st.session_state.get("market_summary", ""))
