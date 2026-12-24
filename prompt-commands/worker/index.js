// Prompt command builder — single-file Worker (ES module). No assets, no deps.
// Flow: 1) type your task  2) pick a command  3) copy the finished prompt.

const RULES = [
  "ตอบเป็นภาษาไทย",
  "แยกให้ชัดว่าอะไรคือ ยืนยันแล้ว / อนุมาน / ยังไม่ทราบ และห้ามแต่งข้อมูลหรือตัวเลข",
  "ถ้าข้อมูลไม่พอ ให้ถามไม่เกิน 3 ข้อ หรือบอกสมมติฐานที่ใช้ให้ชัด แล้วทำต่อ",
  "จบด้วยสรุป 1–2 บรรทัด และขั้นตอนถัดไปที่ควรทำ",
];

const CATS = [
  ["fix", "แก้ปัญหา"],
  ["decide", "ตัดสินใจ / วางแผน"],
  ["check", "ตรวจงาน"],
  ["make", "ปรับปรุง / เขียน"],
  ["biz", "ตลาด / ผู้อ่าน"],
];

// name, cat, title, when, how, outputs[], hint, isNew
const CMDS = [
  ["ROOT", "fix", "หาต้นตอจริง", "ปัญหาเกิดซ้ำ หรือแก้แล้วไม่หาย",
    "หาต้นตอของปัญหาจริง ๆ อย่าแก้เฉพาะอาการ แยกสิ่งที่สังเกตได้ออกจากสิ่งที่เดา ถ้าหลักฐานยังไม่พอให้บอกว่ายังสรุปไม่ได้",
    ["สิ่งที่สังเกตได้ (ข้อเท็จจริงล้วน ๆ)", "สาเหตุที่เป็นไปได้ 3–5 ข้อ เรียงตามความน่าจะเป็น", "หลักฐานที่สนับสนุนและขัดแย้งของแต่ละสาเหตุ", "การตรวจที่ถูกและเร็วที่สุดเพื่อแยกสาเหตุ", "ข้อสรุป: ต้นตอที่น่าจะเป็น พร้อมระดับความมั่นใจ (สูง/กลาง/ต่ำ)", "วิธีแก้ที่ต้นเหตุ และวิธีป้องกันไม่ให้เกิดซ้ำ"],
    "เกิดอะไรขึ้น เกิดตอนไหน/บ่อยแค่ไหน และลองแก้อะไรไปแล้วบ้าง"],
  ["DEBUG", "fix", "หา bug ในโค้ด/ระบบ", "โค้ดหรือระบบทำงานไม่ตรงที่คาด",
    "Debug จากอาการจริง ตรวจจุดที่แยกสาเหตุได้ก่อนแก้โค้ด ห้ามเดาแล้วแก้ทีเดียวหลายจุด",
    ["Expected vs Actual", "ขั้นตอน reproduce และหลักฐาน/error ที่มี", "สมมติฐานหลัก 1 ข้อ และคู่แข่งอย่างน้อย 1 ข้อ", "จุดที่ตรวจเพื่อแยกสมมติฐาน (บอกวิธีตรวจทีละขั้น)", "แพตช์ที่เล็กที่สุดที่แก้ได้", "วิธีเช็กว่าแก้แล้วจริง และไม่กระทบส่วนอื่น"],
    "แปะ error, โค้ดส่วนที่เกี่ยวข้อง, สิ่งที่คาดหวัง, สิ่งที่เกิดจริง"],
  ["WEBFIX", "fix", "ซ่อมเว็บไม่กระทบส่วนอื่น", "เว็บพังเฉพาะจุด ไม่อยากให้รื้อทั้งระบบ",
    "ซ่อมแบบ inspect → reproduce → smallest patch → verify → regression check ห้าม rewrite ทั้งระบบถ้าปัญหาอยู่เฉพาะจุด",
    ["จุดที่ตรวจ (inspect) และสิ่งที่พบ", "วิธี reproduce อาการเดิม", "แพตช์เล็กที่สุด (แสดงเฉพาะส่วนที่เปลี่ยน)", "วิธียืนยันว่าอาการเดิมหายแล้ว", "รายการส่วนอื่นที่ควรเช็กว่าไม่พัง (regression)"],
    "ลิงก์หรือหน้าที่พัง อาการที่เห็น อุปกรณ์/เบราว์เซอร์ที่ใช้"],
  ["DIG", "fix", "ขุดให้ลึก", "คำตอบแรกผิวเผินเกินไป",
    "วิเคราะห์ให้ลึกกว่าระดับผิว อธิบายกลไกว่าทำไมเป็นอย่างนั้น ไม่ใช่แค่บอกว่าเป็นอะไร",
    ["กลไกเบื้องหลัง (ทำไมถึงเป็นแบบนี้)", "สาเหตุย่อยที่ซ้อนกันอยู่", "ข้อจำกัดและเงื่อนไขที่ทำให้ผลต่างไป", "จุดเสี่ยงที่มักมองข้าม", "รายละเอียดที่กระทบผลลัพธ์จริง"],
    "หัวข้อที่อยากให้ลึก และสิ่งที่รู้อยู่แล้ว จะได้ไม่ซ้ำ"],
  ["BREAKDOWN", "fix", "ย่อยปัญหาเป็นส่วนเล็ก", "ปัญหาใหญ่จนไม่รู้จะเริ่มตรงไหน",
    "แบ่งปัญหาเป็นส่วนย่อยที่เป็นอิสระต่อกันมากที่สุด แล้วเรียงตามสิ่งที่ต้องทำก่อน",
    ["รายการส่วนย่อย (แต่ละข้อทำแยกกันได้)", "ผลลัพธ์ที่คาดหวังของแต่ละส่วน", "วิธีตรวจว่าแต่ละส่วนเสร็จแล้ว", "ลำดับการทำและส่วนที่ต้องรอกัน", "ส่วนที่ควรเริ่มก่อน พร้อมเหตุผล"],
    "ปัญหาหรือโปรเจกต์ทั้งหมด และเป้าหมายสุดท้าย"],

  ["SOLUTIONS", "decide", "เสนอหลายวิธีแก้", "อยากเห็นทางเลือกก่อนตัดสินใจ",
    "เสนอ 3–5 วิธีที่ต่างกันจริง ไม่ใช่เวอร์ชันซ้ำของกัน ห้ามแต่งตัวเลขค่าใช้จ่ายถ้าไม่ทราบ",
    ["แต่ละวิธี: หลักการ 1–2 บรรทัด", "ข้อดี", "ข้อเสีย/ความเสี่ยง", "ค่าใช้จ่ายและทรัพยากร (ถ้าทราบ ถ้าไม่ทราบให้บอกว่าไม่ทราบ)", "เงื่อนไขที่ทำให้วิธีนี้สำเร็จ", "วิธีที่แนะนำ 1 ข้อ พร้อมเหตุผล"],
    "ปัญหา ข้อจำกัด (เวลา งบ ทักษะ) และสิ่งที่ลองแล้ว"],
  ["COMPARE", "decide", "เปรียบเทียบตัวเลือก", "มี 2–4 ตัวเลือกและอยากเห็นความต่าง",
    "เทียบตัวเลือกตามเกณฑ์ที่ให้ ถ้าไม่ได้ให้เกณฑ์ ให้เสนอเกณฑ์ก่อนแล้วค่อยเทียบ",
    ["เกณฑ์ที่ใช้เทียบ", "ตารางเปรียบเทียบ (ตัวเลือก × เกณฑ์)", "จุดที่ต่างกันมากที่สุด", "ตัวเลือกที่เหมาะกับสถานการณ์ของฉัน พร้อมเหตุผล"],
    "ตัวเลือกทั้งหมด และสิ่งที่คุณให้ความสำคัญ"],
  ["DECIDE", "decide", "ช่วยตัดสินใจ", "ต้องเลือกหนึ่งอย่างและยังลังเล",
    "ให้น้ำหนักเกณฑ์ ให้คะแนน แล้วสรุปคำแนะนำ บอกด้วยว่าอะไรจะทำให้ควรเปลี่ยนใจ",
    ["เกณฑ์ตัดสินและน้ำหนัก (รวม 100%)", "คะแนนของแต่ละตัวเลือกต่อเกณฑ์ พร้อมเหตุผลสั้น ๆ", "คะแนนรวม", "คำแนะนำ", "เหตุการณ์หรือข้อมูลใหม่ที่ควรทำให้เปลี่ยนคำตอบ"],
    "ตัวเลือก เกณฑ์ที่สำคัญ และเส้นตายในการตัดสินใจ"],
  ["PLAN", "decide", "วางแผนทีละขั้น", "รู้เป้าหมายแล้ว แต่ยังไม่มีขั้นตอน",
    "แปลงเป้าหมายเป็นแผนที่ลงมือทำได้จริง แต่ละขั้นต้องตรวจได้ว่าเสร็จหรือยัง",
    ["เป้าหมายและเกณฑ์สำเร็จ (วัดได้)", "ขั้นตอนเรียงลำดับ พร้อมผู้ทำและเวลาโดยประมาณ", "สิ่งที่ต้องเตรียมก่อนเริ่ม", "ความเสี่ยงและแผนสำรอง", "จุดตรวจความคืบหน้า", "ก้าวแรกที่ทำได้วันนี้"],
    "เป้าหมาย กำหนดเวลา ทรัพยากรที่มี"],
  ["PREMORTEM", "decide", "สมมติว่าแผนล้ม", "ก่อนเริ่มทำจริง อยากรู้ว่าอาจพังตรงไหน",
    "สมมติว่าแผนนี้ล้มเหลวไปแล้ว ย้อนดูว่าเพราะอะไร",
    ["สาเหตุที่ล้ม 5 อันดับแรก", "สัญญาณเตือนล่วงหน้าของแต่ละข้อ", "วิธีป้องกัน", "ข้อที่ต้องแก้ในแผนก่อนเริ่มทำ"],
    "แผนที่จะทำ และสิ่งที่กังวลอยู่"],
  ["GOALS", "decide", "แปลงไอเดียเป็นเป้าหมาย", "มีความต้องการลอย ๆ ยังวัดผลไม่ได้",
    "แปลงความต้องการเป็นเป้าหมายที่ตรวจสอบได้ และระบุข้อมูลที่ยังขาด",
    ["เป้าหมาย 1 ประโยค", "ตัวชี้วัดและค่าที่ถือว่าสำเร็จ", "กรอบเวลา", "เงื่อนไขสำเร็จ/ล้มเหลว", "สิ่งที่ยังไม่มีข้อมูล (ต้องหาก่อน)"],
    "ไอเดียหรือสิ่งที่อยากได้ เหตุผล และเวลาที่มี"],

  ["VERIFY", "check", "ตรวจข้อเท็จจริง", "ก่อนเชื่อหรือนำข้อมูลไปใช้",
    "ตรวจข้อเท็จจริงก่อนสรุป ห้ามเปลี่ยนสิ่งที่ไม่มีหลักฐานให้กลายเป็นข้อเท็จจริง",
    ["ยืนยันแล้ว (พร้อมหลักฐาน/แหล่งที่มา)", "อนุมาน (เหตุผลที่อนุมาน)", "ยังไม่ทราบ (ต้องหาจากไหน)", "ข้อที่ขัดแย้งกันเอง", "สรุปว่าอะไรใช้ได้เลย อะไรต้องตรวจเพิ่ม"],
    "ข้อความหรือข้อมูลที่ต้องการตรวจ"],
  ["COUNTER", "check", "หาข้อโต้แย้งที่แรงที่สุด", "มีข้อสรุปแล้ว อยากรู้ว่าอาจผิดตรงไหน",
    "ท้าทายข้อสรุปปัจจุบันอย่างจริงจัง ไม่ต้องเห็นด้วยเพื่อเอาใจ",
    ["ข้อโต้แย้งที่แข็งแรงที่สุด", "จุดที่ข้อสรุปเดิมอาจผิด", "สมมติฐานที่ซ่อนอยู่", "หลักฐานแบบใดที่ควรทำให้เปลี่ยนข้อสรุป", "ข้อสรุปที่ปรับแล้ว (ถ้าควรปรับ)"],
    "ข้อสรุปหรือแผนของคุณ พร้อมเหตุผลที่เชื่อ"],
  ["GAPS", "check", "หาจุดโหว่", "กลัวว่ามีอะไรตกหล่น",
    "ตรวจหาสิ่งที่ขาด ทั้งข้อมูล เงื่อนไข edge case ความต่อเนื่อง และเกณฑ์สำเร็จ",
    ["รายการจุดโหว่ เรียงจากกระทบผลลัพธ์มากไปน้อย", "ผลกระทบถ้าไม่แก้ของแต่ละข้อ", "วิธีอุดแต่ละข้อ", "สิ่งที่ต้องถามผู้ใช้เพิ่ม"],
    "งานหรือแผนที่อยากให้ตรวจ"],
  ["FINALCHECK", "check", "ตรวจรอบสุดท้าย", "ก่อนส่งงานหรือประกาศว่าเสร็จ",
    "ตรวจกับโจทย์เดิมและเกณฑ์สำเร็จ ตอบเป็นเช็กลิสต์ผ่าน/ไม่ผ่าน ถ้ามีข้อไม่ผ่านให้บอกวิธีแก้",
    ["โจทย์เดิมและเกณฑ์สำเร็จที่ใช้ตรวจ", "เช็กลิสต์ ✅/❌: ความครบ", "เช็กลิสต์ ✅/❌: ความถูกต้อง", "เช็กลิสต์ ✅/❌: ความสอดคล้อง", "เช็กลิสต์ ✅/❌: รูปแบบ", "ข้อผิดพลาดสำคัญที่ต้องแก้ก่อนส่ง", "ตัดสิน: พร้อมส่ง / ยังไม่พร้อม"],
    "โจทย์เดิม เกณฑ์ที่ถือว่าสำเร็จ และงานที่ทำเสร็จแล้ว"],
  ["TEST", "check", "สร้าง test cases", "ต้องการชุดทดสอบที่ใช้ได้จริง",
    "เขียน test ที่ทดสอบพฤติกรรมจริง ไม่ใช่แค่ทำซ้ำสิ่งที่โค้ดเขียนไว้",
    ["เคสเดิมที่พัง (ต้อง fail ก่อนแก้ ผ่านหลังแก้)", "เคสปกติ", "edge cases ที่เกี่ยวข้อง", "regression ที่สำคัญ", "โค้ดทดสอบพร้อมรัน"],
    "ฟังก์ชันหรืออาการที่เคยพัง และภาษา/เฟรมเวิร์กที่ใช้ทดสอบ"],

  ["IMPROVE", "make", "อัปเกรดให้ดีกว่าเดิม", "มีงานอยู่แล้วและอยากให้ดีขึ้น",
    "ประเมินงานกับเป้าหมายจริง แล้วแก้เฉพาะ 3 จุดที่จำกัดคุณภาพมากที่สุด รักษาสิ่งที่ดีอยู่แล้ว ไม่รื้อทั้งหมด",
    ["เป้าหมายที่ใช้ประเมิน", "สิ่งที่ดีอยู่แล้ว (ห้ามแตะ)", "3 จุดที่จำกัดคุณภาพมากที่สุด พร้อมเหตุผล", "งานเวอร์ชันที่อัปเกรดแล้ว", "สิ่งที่เปลี่ยนไปและเหตุผลสั้น ๆ"],
    "แปะงานเดิม และบอกว่างานนี้เอาไปใช้ทำอะไร ใครอ่าน/ใช้"],
  ["REWRITE", "make", "เขียนใหม่", "เปลี่ยนโทนหรือกลุ่มผู้อ่านโดยคงความหมาย",
    "เขียนใหม่ตามโทนและกลุ่มผู้อ่านที่กำหนด คงความหมายเดิมทุกประเด็น ไม่เพิ่มข้อมูลที่ไม่มีในต้นฉบับ",
    ["ข้อความที่เขียนใหม่", "สิ่งที่เปลี่ยน (โทน คำ โครงสร้าง)", "ประเด็นที่คงไว้ครบหรือไม่"],
    "ข้อความต้นฉบับ โทนที่ต้องการ ผู้อ่าน และความยาว"],
  ["MOBILE", "make", "ตรวจเว็บบนมือถือ", "เว็บต้องใช้ดีบนมือถือ",
    "ตรวจ UX บนมือถือก่อน desktop และระบุจุดที่แก้ได้เลย",
    ["Viewport และ horizontal overflow", "Touch target (ขั้นต่ำประมาณ 44px)", "Sticky/fixed elements และ safe area", "Keyboard overlay ตอนกรอกฟอร์ม", "ความอ่านง่าย (ขนาดตัวอักษร คอนทราสต์)", "ความเร็วเมื่อเน็ตช้า", "flow หลักจบได้ในกี่แตะ", "รายการแก้ไข เรียงตามความสำคัญ"],
    "ลิงก์หรือโค้ดของหน้าเว็บ และหน้าที่ผู้ใช้ต้องทำให้สำเร็จ"],

  ["PERSONA", "biz", "จำลองกลุ่มเป้าหมาย", "อยากเข้าใจผู้อ่าน/ลูกค้าก่อนทำงาน",
    "สังเคราะห์ persona จากข้อมูลที่ให้ ถ้าไม่มีข้อมูลจริงให้ติดป้ายว่า “สมมติฐาน” ทุกข้อ",
    ["ข้อมูลที่ใช้ (จริง/สมมติฐาน)", "persona 2–3 แบบ: ชื่อเรียก ลักษณะ", "เป้าหมาย", "ความกังวลและสิ่งที่ทำให้ไม่ซื้อ/ไม่อ่าน", "ข้อจำกัด (เวลา งบ ความรู้)", "พฤติกรรมและช่องทางที่ใช้", "วิธีตรวจสมมติฐานกับคนจริง"],
    "สินค้า/งานของคุณ และข้อมูลผู้ใช้ที่มี (ถ้ามี)"],
  ["MARKET", "biz", "วิเคราะห์ตลาด", "ดูคู่แข่งและช่องว่างของตลาด",
    "วิเคราะห์ตลาด โดยแยกข้อมูลที่ตรวจได้ (ระบุแหล่งและวันที่) ออกจากข้อสันนิษฐาน ห้ามแต่งตัวเลข",
    ["กลุ่มผู้อ่าน/ลูกค้า", "คู่แข่งหลักและจุดเด่น/จุดอ่อน", "รูปแบบความต้องการ", "ช่องว่างที่ยังไม่มีใครตอบ", "ข้อมูลที่ตรวจได้ vs ข้อสันนิษฐาน (แยกตาราง)", "ข้อมูลที่ต้องไปหาเพิ่ม"],
    "ประเภทงาน กลุ่มเป้าหมายที่คิดไว้ และตลาด/ประเทศ"],
  ["COPYWRITER", "biz", "เขียนคำโฆษณา", "ต้องการข้อความขาย/โปรโมต",
    "เขียนโฆษณาสำหรับกลุ่มเป้าหมายที่กำหนด ประโยชน์ต้องตรวจสอบได้ ห้ามแต่งรีวิว คำรับรอง หรือผลลัพธ์",
    ["3 เวอร์ชัน แต่ละเวอร์ชันมี: Hook / ประโยชน์ที่ตรวจได้ / CTA", "ความยาวและโทนที่เหมาะกับช่องทาง", "ข้อความไหนควรทดสอบเทียบกัน"],
    "สินค้า/งาน จุดเด่นจริง กลุ่มเป้าหมาย ช่องทาง ความยาว โทน"],
  ["SUMMARY", "biz", "สรุปให้กระชับ", "ข้อความยาวและอยากได้แก่นเร็ว ๆ",
    "สรุปให้ครบประเด็นสำคัญ ไม่ใส่ความเห็นของตัวเองลงไปในสรุป",
    ["ประเด็นหลัก 3–5 ข้อ", "ตัวเลข/วันที่/ชื่อสำคัญที่ห้ามตกหล่น", "สิ่งที่ต้องตัดสินใจหรือทำต่อ"],
    "แปะข้อความที่จะสรุป และบอกว่าสรุปไปให้ใครอ่าน"],
  ["EXPLAIN", "biz", "อธิบายให้เข้าใจง่าย", "เรื่องยากและอยากเข้าใจจริง ๆ",
    "อธิบายให้คนไม่มีพื้นฐานเข้าใจ ใช้ภาษาง่าย ไม่ข้ามขั้น",
    ["ภาพรวม 1–2 ประโยค", "ตัวอย่างจากชีวิตจริง", "อธิบายทีละขั้น", "ความเข้าใจผิดที่พบบ่อย", "คำถามเช็กความเข้าใจ 2–3 ข้อ"],
    "เรื่องที่อยากเข้าใจ และพื้นความรู้ของคุณตอนนี้"],
];

const DATA = {
  rules: RULES,
  cats: CATS,
  cmds: CMDS.map(([name, cat, title, when, how, outputs, hint]) => ({ name, cat, title, when, how, outputs, hint })),
};

// Runs in the browser. Serialized with toString(), so it must be self-contained.
function client(D) {
  var $ = function (id) { return document.getElementById(id); };
  var st = { cmd: null, len: "normal", scope: false, ask: false, rules: true };
  var toastT;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function find(name) { return D.cmds.filter(function (c) { return c.name === name; })[0]; }

  function build() {
    var c = st.cmd && find(st.cmd);
    if (!c) return "";
    var task = $("task").value.trim();
    var out = [];
    if (st.rules) out.push("[กติกา]\n- " + D.rules.join("\n- "));
    out.push("[คำสั่ง]\n/" + c.name + " — " + c.title);
    out.push("[งานของฉัน]\n" + (task || "(ยังไม่ได้ระบุ — ถ้าข้อมูลไม่พอ ให้ถามฉันก่อนเริ่ม)"));
    out.push("[วิธีทำ]\n" + c.how);
    out.push("[รูปแบบคำตอบ — ตอบตามหัวข้อนี้ตามลำดับ]\n" + c.outputs.map(function (o, i) { return (i + 1) + ". " + o; }).join("\n"));
    var mods = [];
    if (st.len === "short") mods.push("ตอบสั้น กระชับ ไม่เกิน ~10 บรรทัด ตัดคำเกริ่น แต่ต้องคงเงื่อนไข ข้อยกเว้น และข้อควรระวังสำคัญไว้");
    if (st.len === "full") mods.push("ทำเต็มที่ภายในขอบเขต ตรวจข้อเท็จจริง คิด edge cases และทำ final check ให้ครบ เน้นผลลัพธ์ที่พร้อมใช้ ไม่ใช่แค่ยาว");
    if (st.scope) mods.push("ล็อกขอบเขตตามคำขอนี้เท่านั้น ระบุสิ่งที่รวมและไม่รวมไว้ต้นคำตอบ ห้ามลด/ขยาย/เปลี่ยนโจทย์เองโดยไม่บอก");
    if (st.ask) mods.push("ก่อนเริ่มทำ ให้ถามคำถามที่สำคัญที่สุดไม่เกิน 3 ข้อ แล้วรอคำตอบก่อนลงมือ");
    if (mods.length) out.push("[ตัวปรับ]\n- " + mods.join("\n- "));
    return out.join("\n\n");
  }

  function refresh() {
    var c = st.cmd && find(st.cmd), btn = $("copy"), pv = $("preview");
    $("info").textContent = "";
    if (c) {
      $("info").appendChild(el("strong", "", "ใช้เมื่อ: "));
      $("info").appendChild(document.createTextNode(c.when));
      $("task").placeholder = "ควรบอก: " + c.hint;
    } else {
      $("task").placeholder = "เช่น เว็บของฉันกดปุ่มแล้วไม่มีอะไรเกิดขึ้น / อยากเลือกระหว่างสองแผนนี้ ...";
    }
    pv.textContent = c ? build() : "เลือกคำสั่งในขั้นที่ 2 แล้วข้อความที่พร้อมคัดลอกจะขึ้นที่นี่";
    pv.classList.toggle("dim", !c);
    btn.disabled = !c;
    btn.textContent = c ? "คัดลอก /" + c.name : "เลือกคำสั่งก่อน";
  }

  function say(msg) {
    var t = $("toast"); t.textContent = msg; t.classList.add("on");
    clearTimeout(toastT); toastT = setTimeout(function () { t.classList.remove("on"); }, 1800);
  }
  function copy() {
    var text = build();
    if (!text) return;
    var ok = function () { say("คัดลอกแล้ว — ไปวางในแชทได้เลย"); };
    var fb = function () {
      var t = el("textarea"); t.value = text; t.style.cssText = "position:fixed;opacity:0";
      document.body.appendChild(t); t.select();
      try { document.execCommand("copy"); ok(); } catch (e) { say("คัดลอกไม่ได้ ลองกดค้างที่ข้อความตัวอย่าง"); }
      t.remove();
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(ok, fb); else fb();
  }

  // Step 2: command picker
  var pick = $("pick");
  D.cats.forEach(function (cat) {
    var g = el("div", "grp");
    g.appendChild(el("div", "gl", cat[1]));
    var row = el("div", "row");
    D.cmds.filter(function (c) { return c.cat === cat[0]; }).forEach(function (c) {
      var b = el("button", "opt");
      b.type = "button"; b.dataset.name = c.name;
      b.appendChild(el("span", "on", "/" + c.name));
      b.appendChild(el("span", "ot", c.title));
      b.addEventListener("click", function () {
        st.cmd = c.name;
        Array.prototype.forEach.call(pick.querySelectorAll(".opt"), function (x) {
          var on = x.dataset.name === c.name;
          x.classList.toggle("sel", on); x.setAttribute("aria-pressed", on);
        });
        refresh();
      });
      row.appendChild(b);
    });
    g.appendChild(row); pick.appendChild(g);
  });

  // Step 3: modifiers
  Array.prototype.forEach.call(document.querySelectorAll("input[name=len]"), function (r) {
    r.addEventListener("change", function () { st.len = r.value; refresh(); });
  });
  $("scope").addEventListener("change", function (e) { st.scope = e.target.checked; refresh(); });
  $("ask").addEventListener("change", function (e) { st.ask = e.target.checked; refresh(); });
  $("rules").addEventListener("change", function (e) { st.rules = e.target.checked; refresh(); });
  $("task").addEventListener("input", refresh);
  $("copy").addEventListener("click", copy);
  refresh();
}

const CSS = `
:root{color-scheme:light dark;--bg:#f6f7f9;--fg:#1b1f24;--mut:#5b6672;--card:#fff;--bd:#d5dbe2;--ac:#2f6fed;--acfg:#fff;--soft:#e8f0ff}
@media(prefers-color-scheme:dark){:root{--bg:#12151a;--fg:#e8ecf1;--mut:#9aa6b2;--card:#1a1f26;--bd:#2f3742;--ac:#6b9bff;--acfg:#0b1220;--soft:#1d2a44}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,"Noto Sans Thai","Sarabun",sans-serif;
 padding:0 max(16px,env(safe-area-inset-right)) 0 max(16px,env(safe-area-inset-left))}
main{max-width:760px;margin:0 auto;padding-bottom:calc(110px + env(safe-area-inset-bottom))}
header{padding:22px 0 4px}
h1{margin:0 0 4px;font-size:1.45rem}
.sub{margin:0;color:var(--mut);font-size:.95rem}
h2{display:flex;gap:10px;align-items:center;font-size:1.05rem;margin:26px 0 8px}
h2 i{flex:none;width:28px;height:28px;border-radius:50%;background:var(--ac);color:var(--acfg);font-style:normal;font-size:.9rem;display:grid;place-items:center}
#task{width:100%;min-height:120px;padding:12px 14px;border:1px solid var(--bd);border-radius:12px;background:var(--card);color:var(--fg);font:inherit;resize:vertical}
.grp{margin:0 0 14px}
.gl{font-size:.85rem;color:var(--mut);margin:0 0 6px}
.row{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.opt{display:flex;flex-direction:column;align-items:flex-start;gap:0;text-align:left;min-height:56px;padding:8px 12px;border:1px solid var(--bd);border-radius:12px;background:var(--card);color:var(--fg);font:inherit;cursor:pointer}
.opt .on{font:600 .8rem ui-monospace,monospace;color:var(--ac)}
.opt .ot{font-size:.9rem;line-height:1.35}
.opt.sel{border-color:var(--ac);background:var(--soft);box-shadow:0 0 0 1px var(--ac) inset}
#info{margin:8px 0 0;padding:8px 12px;border-radius:10px;background:var(--soft);font-size:.9rem;min-height:0}
#info:empty{display:none}
.mods{display:grid;gap:4px}
.seg{display:flex;border:1px solid var(--bd);border-radius:12px;overflow:hidden;background:var(--card)}
.seg label{flex:1;text-align:center;min-height:44px;display:grid;place-items:center;cursor:pointer;font-size:.92rem}
.seg input{position:absolute;opacity:0;pointer-events:none}
.seg input:checked+span{background:var(--ac);color:var(--acfg);width:100%;height:100%;display:grid;place-items:center;font-weight:600}
.seg span{width:100%;height:100%;display:grid;place-items:center;padding:6px}
.chk{display:flex;gap:10px;align-items:center;min-height:44px;font-size:.95rem;cursor:pointer}
.chk input{width:20px;height:20px;flex:none}
.chk small{display:block;color:var(--mut);font-size:.8rem;line-height:1.3}
#preview{white-space:pre-wrap;overflow-wrap:anywhere;margin:0;padding:14px;border:1px dashed var(--bd);border-radius:12px;background:var(--card);font:.85rem/1.6 ui-monospace,"Noto Sans Thai",monospace;max-height:50vh;overflow:auto}
#preview.dim{color:var(--mut);font-family:inherit;font-size:.92rem}
.bar{position:fixed;left:0;right:0;bottom:0;padding:10px max(16px,env(safe-area-inset-right)) calc(10px + env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left));background:var(--bg);border-top:1px solid var(--bd)}
#copy{display:block;width:100%;max-width:760px;margin:0 auto;min-height:52px;border:0;border-radius:14px;background:var(--ac);color:var(--acfg);font:inherit;font-size:1.05rem;font-weight:700;cursor:pointer}
#copy:disabled{opacity:.45;cursor:not-allowed}
#toast{position:fixed;left:50%;bottom:calc(84px + env(safe-area-inset-bottom));transform:translate(-50%,16px);opacity:0;pointer-events:none;background:var(--fg);color:var(--bg);padding:10px 18px;border-radius:999px;transition:.2s;white-space:nowrap}
#toast.on{opacity:1;transform:translate(-50%,0)}
`;

function page() {
  return `<!doctype html>
<html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>สร้างคำสั่ง Prompt</title>
<style>${CSS}</style></head>
<body><main>
<header><h1>สร้างคำสั่ง Prompt</h1><p class="sub">3 ขั้น: บอกงาน → เลือกคำสั่ง → กดคัดลอก แล้วไปวางในแชท</p></header>

<h2><i>1</i>บอกงานหรือปัญหาของคุณ</h2>
<textarea id="task" aria-label="งานหรือปัญหาของคุณ" placeholder=""></textarea>

<h2><i>2</i>เลือกคำสั่ง</h2>
<div id="pick"></div>
<div id="info"></div>

<h2><i>3</i>ปรับแต่ง (ไม่ต้องแตะก็ได้)</h2>
<div class="mods">
 <div class="seg" role="radiogroup" aria-label="ความยาวคำตอบ">
  <label><input type="radio" name="len" value="short"><span>สั้น</span></label>
  <label><input type="radio" name="len" value="normal" checked><span>ปกติ</span></label>
  <label><input type="radio" name="len" value="full"><span>ละเอียดสุด</span></label>
 </div>
 <label class="chk"><input id="scope" type="checkbox"><span>ล็อกขอบเขต<small>ห้ามเปลี่ยนหรือขยายโจทย์เอง</small></span></label>
 <label class="chk"><input id="ask" type="checkbox"><span>ให้ถามฉันก่อนทำ<small>ถามไม่เกิน 3 ข้อแล้วรอคำตอบ</small></span></label>
 <label class="chk"><input id="rules" type="checkbox" checked><span>แนบกติกากลาง<small>ตอบไทย ไม่แต่งข้อมูล แยกข้อเท็จจริงกับสมมติฐาน</small></span></label>
</div>

<h2>ตัวอย่างข้อความที่จะคัดลอก</h2>
<pre id="preview"></pre>
</main>
<div class="bar"><button id="copy" type="button" disabled>เลือกคำสั่งก่อน</button></div>
<div id="toast" role="status"></div>
<script>(${client.toString()})(${JSON.stringify(DATA).replace(/</g, "\\u003c")});</script>
</body></html>`;
}

export default {
  async fetch(request) {
    const { pathname } = new URL(request.url);
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", { status: 405, headers: { allow: "GET, HEAD" } });
    }
    if (pathname !== "/" && pathname !== "/index.html") {
      return new Response("Not Found", { status: 404 });
    }
    return new Response(request.method === "HEAD" ? null : page(), {
      headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-cache" },
    });
  },
};
