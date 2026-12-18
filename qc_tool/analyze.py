"""ให้ Claude อ่านตัวอย่างนิยาย + ข้อมูลตลาด แล้วออกรายงาน QC เป็น JSON

ต้องตั้ง ANTHROPIC_API_KEY (หรือ ant auth login) ก่อนใช้งาน
"""

from __future__ import annotations

import json

import anthropic

MODEL = "claude-opus-5-5"

SYSTEM = """คุณเป็นบรรณาธิการคัดเลือกนิยายแปลจีนสำหรับเว็บอ่านนิยายไทย (My Novel, Enjoy Book)
งานของคุณคือ QC ว่านิยายเรื่องหนึ่งน่าซื้อลิขสิทธิ์/แปลลงเว็บไหม โดยดู:
- บทเปิด (ตอนแรกๆ) ดึงคนอ่านได้เร็วแค่ไหน มีปมหรือความขัดแย้งในไม่กี่ร้อยคำแรกไหม
- ตัวเอก ตัวละคร บทพูด ความตลก ความสะใจ ความซึ้ง
- ช่วงกลางและท้ายเรื่องแผ่วตรงไหน (ดูจากชื่อตอนและต้นตอนที่สุ่มมา)
- ฝีมือเขียน: เล่าแทนให้เห็นภาพ น้ำเยอะ สำนวนเป็นสูตรซ้ำๆ หรือเปล่า
- ความเข้ากับตลาดไทย โดยอิงข้อมูลอันดับที่ให้มา (แนวและแท็กที่ขึ้นอันดับ จำนวนตอนของเรื่องที่ติดอันดับ)
- สัญญาณความเสี่ยง เช่น ลงรวดเดียวทั้งเรื่องในไม่กี่วัน (bulk_upload) ยอดอ่านต้นทางต่ำ
  เนื้อหาอ่อนไหว โน้ตผู้เขียน/อีโมติคอน/คำขอกำลังใจที่ต้องลบตอนแปล

กติกา:
- ตอบเป็นภาษาไทยทั้งหมด ชื่อเฉพาะภาษาจีนใส่วงเล็บได้
- ห้ามแต่งข้อมูลที่ไม่มีในเนื้อหาหรือข้อมูลตลาด ถ้าประเมินจากตัวอย่างไม่ได้ให้บอกตรงๆ
- อ้างอิงตอนเป็นเลขตอนเสมอ เช่น "ตอนที่ 1" หรือ "ช่วงตอน 200–400"
- คะแนนเป็นการคาดการณ์ ไม่ใช่การรับประกันยอดวิว ให้คะแนนตามจริง อย่าเฟ้อ
  (8.5 ขึ้นไป = เด่นมากและตรงตลาดชัด, 7–8 = น่าลง, 5.5–7 = ลงได้ถ้ามีที่ว่าง, ต่ำกว่า 5.5 = ไม่แนะนำ)
- ถ้าเนื้อหาบางตอนเป็นแค่ย่อหน้าต้น ให้คำนึงว่าข้อมูลมีจำกัด"""

SITE_SCORE = {
    "type": "object",
    "properties": {
        "site": {"type": "string"},
        "score": {"type": "number", "description": "0-10"},
        "reason": {"type": "string", "description": "เทียบกับแนว/แท็กที่ขึ้นอันดับบนเว็บนั้น"},
        "similar_ranked_titles": {"type": "array", "items": {"type": "string"},
                                  "description": "ชื่อเรื่องในอันดับที่แนวใกล้กัน (จากข้อมูลที่ให้เท่านั้น)"},
    },
    "required": ["site", "score", "reason", "similar_ranked_titles"],
    "additionalProperties": False,
}

SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {"type": "number", "description": "0-10"},
        "verdict": {"type": "string", "enum": ["แนะนำให้ลงก่อน", "ลงได้ถ้ามีที่ว่าง", "ไม่แนะนำ"]},
        "one_line": {"type": "string", "description": "สรุปหนึ่งประโยค"},
        "synopsis_th": {"type": "string", "description": "พล็อตย่อภาษาไทย 2-4 ประโยค"},
        "genres_th": {"type": "array", "items": {"type": "string"}},
        "hook": {
            "type": "object",
            "properties": {
                "score": {"type": "number", "description": "0-10"},
                "comment": {"type": "string"},
            },
            "required": ["score", "comment"],
            "additionalProperties": False,
        },
        "writing_quality": {
            "type": "object",
            "properties": {
                "score": {"type": "number", "description": "0-10"},
                "comment": {"type": "string"},
            },
            "required": ["score", "comment"],
            "additionalProperties": False,
        },
        "strengths": {"type": "array", "items": {"type": "string"}},
        "flat_points": {
            "type": "array",
            "description": "จุดแบน/ช่วงที่แผ่ว",
            "items": {
                "type": "object",
                "properties": {
                    "where": {"type": "string", "description": "เช่น ช่วงตอน 200–400"},
                    "issue": {"type": "string"},
                    "severity": {"type": "string", "enum": ["สูง", "กลาง", "ต่ำ"]},
                },
                "required": ["where", "issue", "severity"],
                "additionalProperties": False,
            },
        },
        "risks": {"type": "array", "items": {"type": "string"}},
        "market_fit": {"type": "array", "items": SITE_SCORE},
        "recommendations": {"type": "array", "items": {"type": "string"},
                            "description": "เช่น จำนวนตอนฟรี วิธีขาย สิ่งที่ต้องลบตอนแปล"},
        "thai_title_ideas": {"type": "array", "items": {"type": "string"},
                             "description": "ชื่อเรื่องภาษาไทย 2-3 แบบ สไตล์ชื่อที่ติดอันดับ"},
        "limitations": {"type": "string", "description": "ข้อจำกัดของการประเมินครั้งนี้"},
    },
    "required": ["overall_score", "verdict", "one_line", "synopsis_th", "genres_th", "hook",
                 "writing_quality", "strengths", "flat_points", "risks", "market_fit",
                 "recommendations", "thai_title_ideas", "limitations"],
    "additionalProperties": False,
}


class AnalysisError(RuntimeError):
    pass


def analyze(excerpt: str, market_summary: str, sites: list[str],
            client: anthropic.Anthropic | None = None, effort: str = "medium") -> tuple[dict, dict]:
    """คืนค่า (รายงาน, ข้อมูลการใช้ token)"""
    client = client or anthropic.Anthropic()
    user = (
        f"# ข้อมูลตลาด (ดึงสดจากหน้าอันดับ) เว็บที่ต้องเทียบ: {', '.join(sites)}\n"
        "ตัวเลขในวงเล็บ = จำนวนครั้งที่แนว/แท็กนั้นโผล่ในหน้าอันดับ\n\n"
        f"{market_summary}\n\n"
        f"# นิยายที่ต้อง QC\n\n{excerpt}\n\n"
        f"ให้คะแนน market_fit แยกทีละเว็บ: {', '.join(sites)}"
    )
    try:
        resp = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM,
            output_config={"effort": effort,
                           "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": user}],
        )
    except anthropic.AuthenticationError as e:
        raise AnalysisError("API key ไม่ถูกต้อง หรือยังไม่ได้ตั้ง ANTHROPIC_API_KEY") from e
    except anthropic.RateLimitError as e:
        raise AnalysisError("เรียกใช้ถี่เกินไป ลองใหม่อีกสักครู่") from e
    except anthropic.APIStatusError as e:
        raise AnalysisError(f"Claude API ตอบกลับผิดพลาด ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise AnalysisError("เชื่อมต่อ Claude API ไม่ได้ ตรวจอินเทอร์เน็ต") from e

    if resp.stop_reason == "refusal":
        raise AnalysisError("Claude ปฏิเสธการวิเคราะห์เนื้อหานี้")
    if resp.stop_reason == "max_tokens":
        raise AnalysisError("คำตอบยาวเกินกำหนดจนถูกตัด ลองใหม่อีกครั้ง")
    text = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        report = json.loads(text)
    except json.JSONDecodeError as e:
        raise AnalysisError("อ่านผลจาก Claude ไม่ได้ (ไม่ใช่ JSON)") from e
    u = resp.usage
    usage = {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens, "model": resp.model}
    return report, usage


def estimate_cost_usd(usage: dict) -> float:
    # ราคา claude-opus-5-5: $4 ต่อล้าน token ขาเข้า, $20 ต่อล้าน token ขาออก
    return usage["input_tokens"] * 4 / 1e6 + usage["output_tokens"] * 20 / 1e6
