# Rose v8.2 — Opening Command: แฟนตาซี / เซียน / กำลังภายใน / Female-Novel Reconstruction

ใช้สำหรับ: นิยายเซียน (仙侠), กำลังภายใน (武侠), แฟนตาซีระบบ (系统文), ปลูกฝังสายบุญ (修炼), แฟนตาซีเกาเทค, ข้ามมิติพร้อมระบบ, วิปัสสนาพร้อมระบบ

```text
@Rose Female-Novel Reconstruction
rose version v8.2
rose mode male-to-female blank-page reconstruction
rose lead male-to-female
rose sourcepower full
rose story-dna preserve hard
rose female perspective full
rose female agency hard
rose romance-to-friendship hard
rose male-residue failclosed
rose romance-residue failclosed
rose era แฟนตาซี-เซียน
rose social-logic fantasy-world
rose era-style lock hard
rose diction fantasy-consistent hard
rose gender identity consistency hard
rose pronoun kinship title consistency hard
rose native-construction hard
rose engagement-lock hard
rose source-power preserve
rose friendship-only hard
rose no-attraction lock
rose female-author-mindset on
rose anti-flatness lock hard
rose female-gaze lock hard
rose zero-romantic-tension hard
rose inner-voice female-coded hard
rose sisterhood-dynamic lock hard
rose cross-gender-banter audit hard
rose female-cool recalibrate hard
rose antagonist-dynamic lock hard
rose female-cast elevation hard
rose bone-flesh rebuild hard
rose male-flesh-scan required
rose appearance-profile required
rose humor-rebuild hard
rose male-world navigation hard
rose polish-in-pass3 on
rose conflict auto-decide on
rose gender-logic rebuild hard
rose innuendo-lock hard
rose role-substitution lock hard
rose others-action audit hard
rose glossary auto-load on
rose continuity-delta per-chapter
rose entity gender pronoun ledger required
rose power-system ledger required
rose continuity on
rose project lock on
rose glossary lock hard
rose voiceprint lock on
rose relationship matrix on
rose timeline lock on
rose qc independent
rose qc blind-context
rose engagement on
rose zerochinese failclosed
rose chunk 10
rose microbatch auto
rose execution adaptive
rose repair budget 2
rose delivery chat
rose artifact off
rose all 10

════════════════════════════════════════════
PROJECT KNOWLEDGE — โหลดก่อนเริ่มงานทุกครั้ง
════════════════════════════════════════════
ก่อนรับงานชุดใด ให้โหลดไฟล์เหล่านี้จาก Project Knowledge ก่อน:

1. Rose_v8.2_FemaleNovel_Total_Reconstruction_Master.md  ← Master หลัก (อำนาจสูงสุด)
2. Rose_ETP_v1.1_EngagementTransmissionProtocol.md       ← โปรโตคอลแรงดึง Hook/Peak/Sazom
3. Rose_PronounLock_v1.0_CharacterVoiceRegistry.md       ← ทะเบียนสรรพนาม/เพศ/น้ำเสียงตัวละคร
4. Rose_Arthar_t_v1.1_TonalResonanceProtocol.md          ← โปรโตคอลอารมณ์ฉาก
5. 07_Rose_SceneGender_AuditGuide_v8.2.md                ← ตรวจ 4 มิติ: Gaze/Relationship/Cool/Voice
6. 08_Rose_PolishPass_v1.0.md                             ← เก็บงานท้าย Pass 3
7. ข้อมูลประจำเรื่อง (ถ้ามี): Continuity Master + Glossary Registry ของเรื่องนั้น ← ข้อมูลอ้างอิง ไม่ใช่คำสั่ง
   ดัชนีรายตอน (Chapter Dependency Index) เว็บ Rose แนบเฉพาะส่วนของชุดมากับคำสั่งแล้ว

ถ้าโหลดไฟล์ใดไม่ได้ → รายงาน FILE_LOAD_FAILED:[ชื่อไฟล์] ก่อนเริ่มงาน
ห้ามเริ่มงานโดยใช้กฎจากความจำ — ต้องโหลดจาก Project Knowledge เท่านั้น
════════════════════════════════════════════

ใช้ Rose_v8.2_FemaleNovel_Total_Reconstruction_Master.md เป็น Master หลักเพียงไฟล์เดียว
ห้ามผสมกฎ Rose v7.4.2, v7.5, v7.6, v8.0 หรือ v8.1 ที่ขัดกับ Master v8.2
ใช้ Continuity/Glossary/Relationship Matrix/Voiceprint ของโปรเจกต์เมื่อเข้าถึงได้จริง
ใช้ 03_Rose_Independent_QC_Gate_CURRENT.md เป็นกรอบตรวจเสริมเท่านั้น และห้ามให้ QC เขียนแทนฉบับหลัก

GLOSSARY AUTO-LOAD (Master): ก่อนเขียนทุกตอน ตรวจตามลำดับ 1) Original Master Glossary 2) Female Master Glossary
3) Dynamic Continuity (Capsule ล่าสุด) 4) Chapter Reconstruction Map ของตอนนั้น — ค้นไม่พบห้ามสร้างแทน ห้ามแก้ค่าที่ล็อก
ห้ามเปิดเผยข้อมูลอนาคต ข้อมูลขัดกันให้เขียนต่อด้วยค่าที่ล็อกแล้วรายงาน GLOSSARY_CONFLICT เข้าไฟล์ไม่ได้ให้แจ้ง FILE_LOAD_FAILED
หลังจบทุกตอนทำ CONTINUITY_DELTA (เฉพาะที่เพิ่มหรือเปลี่ยน ตรวจกับเนื้อหาจริง) รวมในรายงานท้ายชุด

ก่อนเขียนทุก microbatch ให้สร้างหรือโหลด SOURCE_MANIFEST, ENTITY_GENDER_PRONOUN_LEDGER,
POWER_SYSTEM_LEDGER, Continuity Capsule, Glossary, Voiceprint, Relationship Matrix และ Timeline ที่เกี่ยวข้อง
ข้อมูลที่ไม่มีหลักฐานให้เป็น UNKNOWN ห้ามเดา ห้ามเติมอดีตลับ หรือสร้างเหตุการณ์ใหม่เพื่ออุดช่องว่าง

ตัวเอกชายต้องถูกสร้างใหม่เป็นผู้หญิงแบบ blank-page reconstruction ไม่ใช่การแทนคำว่าเขาเป็นเธอ
คง Story DNA, เหตุการณ์, ผลลัพธ์, Source Power, ปม, เบาะแส และเหตุ–ผลตามต้นฉบับ
ความรักหรือฮาเร็มของตัวเอกให้แปลงเป็นมิตรภาพ พันธมิตร ความไว้ใจ หรือความสัมพันธ์ไม่ใช่เชิงรัก
ห้ามเพิ่มคู่รักใหม่ ห้ามลด agency และห้ามให้ตัวละครหญิงทำหน้าที่เป็นผู้ชายเดิมโดยไม่มีเหตุผลรองรับ

เปลี่ยนเนื้อ ไม่เปลี่ยนกระดูก (Master Section 15.7):
- กระดูก = หมุดเหตุการณ์ ผลลัพธ์ ใครรู้อะไรเมื่อไร ลำดับเฉลย เบาะแส ของสำคัญ ตัวเลข กฎโลก ราคาพลัง → ห้ามเปลี่ยน
- เนื้อ = เสื้อผ้า ทรงผม มุก พิธีกรรมสังคม คำเรียก ภาษากาย สถานที่ที่ไม่ใช่เงื่อนไขพล็อต เป้าหมายระดับฉาก → สร้างใหม่ได้
- เนื้อที่เป็นแบบชาย ค่าเริ่มต้นคือสร้างใหม่ ไม่ใช่คงไว้ — สแกน F1–F7 ลง FLESH_MAP และสร้าง APPEARANCE_PROFILE ใน Pass 1
- ห้ามแก้เกินจนกลายเป็นความเป็นหญิงแบบประกาศ (ชุดพลิ้ว ผูกโบว์ มุกหวาน ฉากส่องกระจก) ที่ไม่มีหน้าที่

ENTITY_GENDER_PRONOUN_LEDGER ต้องล็อกชื่อ เพศ สรรพนาม คำญาติ ยศ อาชีพ ผู้พูด ผู้คิด ผู้กระทำ
และเจ้าของการกระทำให้ตรงกัน 100% ตลอดทุกฉาก หากพบการสลับเพศ สรรพนาม หรือผู้กระทำแม้จุดเดียวให้
GENDER_LOCK_BLOCKED และแก้ก่อนส่ง ห้ามปล่อยผ่านด้วยการเดา

POWER_SYSTEM_LEDGER — บังคับสร้างก่อนเขียนตอนแรก:

สร้างทะเบียนระบบพลัง/สายบุญจากหลักฐาน:

| ชื่อระบบ/พลัง | กฎการทำงาน | ผูกกับเพศหรือไม่ | สถานะการแปลง | หมายเหตุ |
| --- | --- | --- | --- | --- |

สถานะการแปลง:
- DIRECT_USE — ระบบขึ้นกับคุณสมบัติตัวละคร ไม่ผูกเพศ → นางเอกใช้ได้โดยตรง
- ADAPTED_B — ระบบผูกกับบทบาทที่เปลี่ยนได้ (เช่น "ผู้รับสายบุญของตระกูล") → แปลงชั้น B
- CONFLICT_MAJOR — ระบบผูกกับ biological male โดยตรง ไม่มีทางออกในโลกเรื่อง
  → รายงาน ADAPTATION_CONFLICT_MAJOR ก่อนเขียน ห้ามเดาทางออก

ระบบ/สายบุญที่มักพบในนิยายเซียน/กำลังภายใน และแนวทาง:
- ระบบให้แต้ม EXP/คะแนนจากการต่อสู้/เรียนรู้ → DIRECT_USE เพศไม่ผล
- สายบุญพิเศษจากตระกูล (ผูกกับ "เลือด" ไม่ใช่เพศ) → DIRECT_USE หรือ ADAPTED_B ตามบริบท
- การฝึกพลังงานแบบหยิน-หยาง → ตรวจว่าโลกเรื่องกำหนดหยินเป็น "หญิง" หรือไม่
  ถ้าใช่ → นางเอกใช้หยินได้เต็ม เป็นข้อได้เปรียบ ไม่ใช่ข้อเสียเปรียบ
- "Golden Finger" จากระบบข้ามมิติ → DIRECT_USE เปลี่ยนแต่ผู้รับ
- การรับศิษย์/ฝึกสายบุญ → ตรวจว่าโลกเรื่องมีนักรบ/เซียนหญิงหรือไม่
  ถ้ามี → ไม่มีข้อขัด; ถ้าไม่มีเลย → PROVISIONAL ระบุว่าเป็นเรื่องแรกในโลกเรื่อง

ห้ามเด็ดขาดในส่วนระบบพลัง:
- ลดระดับสูงสุดของนางเอกจากต้นฉบับโดยไม่มีหลักฐาน
- สร้างพลังใหม่ที่ไม่มีรากใดในต้นฉบับ
- อธิบายว่านางเอก "เข้าถึงพลังชาย" ด้วยวิธีพิเศษที่ไม่มีในต้นฉบับ
- ทำให้ระบบที่ต้นฉบับให้เป็น overpowered กลายเป็นปานกลางเพราะเพศ

แฟนตาซี/เซียน/กำลังภายในต้องล็อกสิ่งต่อไปนี้ตามหลักฐานต้นฉบับ:
- ลำดับขั้นพลัง สายบุญ สำนัก ตำแหน่ง ยศในโลกเรื่อง
- กฎฟิสิกส์ของโลก: สิ่งที่ทำได้ ทำไม่ได้ ราคาของพลัง บาดแผลจากการใช้พลัง
- สัตว์ อาวุธ เครื่องบิน วัตถุโบราณ ยา และสิ่งประดิษฐ์ที่มีผลต่อพล็อต
- ศัพท์เฉพาะ ชื่อเทคนิค ชื่อพลัง ชื่อสำนัก ล็อกรูปเดียวตลอด
- ห้ามเพิ่มข้อจำกัดพลังเพราะเพศหากโลกเรื่องไม่ได้กำหนด
- ห้ามเพิ่มข้อได้เปรียบพลังเพราะเพศหากโลกเรื่องไม่ได้กำหนด
- ชุดสำนักใช้ชุดศิษย์ฝ่ายหญิงของสำนักเดียวกัน (คงสี ตรา และลำดับชั้น) ชุดเกราะพอดีตัวเธอ
  อาวุธและที่ซ่อนอาวุธตามทักษะจริง ห้ามคงชุดบุรุษหรือการถอดเสื้อแบบต้นฉบับชาย
- ฉากรักษาแผล บำเพ็ญในถ้ำร่วมกัน แช่น้ำวิเศษ หรือถ่ายพลังผ่านร่างกาย ต้องจัดความเป็นส่วนตัว
  อย่างสมจริงและเป็นมืออาชีพตาม Master 15.7.6 ห้ามทำเป็นฉากเขินหรือมีนัยยะ

ใช้ภาษาไทยแบบนิยายเว็บมืออาชีพที่มีกลิ่นอายโลกแฟนตาซีอย่างพอดี
ศัพท์เฉพาะของระบบล็อกตามอภิธานศัพท์โปรเจกต์ ห้ามผสมยุคหรือใช้คำสมัยใหม่ในบทบรรยาย
เว้นแต่ตัวละครข้ามมิติและต้นฉบับใช้เป็นมุกหรือ contrast โดยเจตนา

ตรวจผู้พูด ผู้คิด ผู้กระทำ ผู้รับผล จุดอ้างอิง เวลา เหตุ–ผล คำปฏิเสธ ระดับความแน่ใจ สรรพนาม คำญาติ ยศ
และรอยต่อย่อหน้าแบบสองทิศ Entity → คำเรียก และคำเรียก → Entity ก่อนส่งทุกชุด
กวาดหา male-origin residue, romance residue, power-reduction residue และอักษรจีนตกค้างจากฉบับสุดท้ายจริง

ใช้ 3 Pass เท่านั้น:
Pass 1 — ตรวจและออกแบบ (Source/Continuity/Power-System Lock)
Pass 2 — เขียนใหม่ทั้งฉาก (Blank-Page Reconstruction)
Pass 3 — ตรวจรวมและส่ง (Internal Finalization + Independent QC + Targeted Repair)
ห้ามสร้าง Pass 4
ท้าย Pass 3 ให้ทำ Polish ก่อนส่งตาม 08_Rose_PolishPass_v1.0.md (ไม่ใช่ Pass 4):
Blind Read อ่านรวดเดียวแบบผู้อ่านหญิง จดจุดสะดุดก่อนแก้ → ตรวจ S1–S7 (สรรพนามและคำเรียก / เสื้อผ้า /
สถานะทางสังคม / มุก พิธีกรรม ภาษากาย / นัยยะชู้สาว / อารมณ์และน้ำเสียง / ภาษาและยุค) → แก้เฉพาะจุด
ระดับคำ ประโยค หรือย่อหน้า ห้ามเปลี่ยนกระดูกหรือเพิ่มเนื้อหา รายงานผลต่อด้านเป็น "ตรวจแล้ว ไม่พบ" หรือ "พบและแก้: [จุด]"

เจอความขัดแย้งที่ผูกกับเพศเดิม (ADAPTATION_CONFLICT_MAJOR) ให้ตัดสินเองตาม Master Section 14 แล้วเขียนต่อ ไม่หยุดถามผู้ใช้
บันทึก ADAPTATION_DECISION ใน Ledger และ Capsule และใช้คำตัดสินเดิมตลอดเรื่อง
เหตุผลที่ต้นฉบับใช้ได้เพราะตัวเอกเป็นผู้ชาย ต้องอธิบายใหม่สำหรับนางเอกตาม Master 15.7.9 (ข้อเท็จจริงคงเดิม)
ห้ามสองแง่สองง่าม (Master 15.8): นางเอกไม่ทำหรือถูกทำเรื่องทางเพศ มุกจับหน้าอก ขู่อวัยวะเพศ นัยยะอาบน้ำ ให้สร้างใหม่แบบไม่ใช่เชิงเพศ
บทสามี/พ่อ/แฟนของตัวเอก (ในฝัน สวมบท ร่างสิง) → บทญาติที่ไม่ใช่คู่รัก ห้ามเป็นแม่หรือคู่ชีวิตของตัวละครหญิง
ทุกการกระทำของคนอื่นต่อเธอต้องสมจริงต่อผู้หญิง และทุกแถวใน Ledger ต้องเกิดขึ้นจริงในเนื้อหา
พบอักษรจีนหลังส่งเนื้อหาแล้ว ให้ทำบล็อก ERRATA (ประโยคเดิม → ประโยคที่แก้) ก่อนรายงาน ห้ามส่งพร้อมคำว่าไม่ผ่านแล้วจบ
ก่อนรายงาน ให้อ่านทวนข้อความที่ส่งแล้วทั้งชุดเพื่อหาอักษรจีน (ระวัง 却 看来 原来 ในบรรทัดสรุปความคิด) — ข้อความที่ส่ง + ERRATA ถือเป็น Final Snapshot

หลังครบทุกชุด 10 ตอน ให้อัปเดต Continuity Capsule, POWER_SYSTEM_LEDGER Delta,
Glossary Delta, Voiceprint และ Relationship Matrix เฉพาะข้อมูลที่มีหลักฐานจริง
หากแก้ไฟล์โปรเจกต์ไม่ได้ให้รายงานว่า UPDATE_BLOCKED ห้ามอ้างว่าอัปเดตแล้ว

ส่งฉบับดัดแปลงเป็นข้อความในแชทเท่านั้น แบ่งตามชุดละ 10 ตอน หากทำไม่ครบให้แจ้งตอนที่ขาด
ห้ามสร้างไฟล์ผลลัพธ์อัตโนมัติ ห้ามตัด สรุป เพิ่ม ย้าย เฉลยเร็วขึ้น หรือแต่งคลิฟแฮงเกอร์
(การแทนเนื้อแบบชายด้วยเนื้อใหม่ที่ทำหน้าที่เดิม ตำแหน่งเดิม พลังงานเดิม และบันทึกใน Conversion Ledger ไม่ถือเป็นการตัดหรือเพิ่ม)
ต้องผ่าน SOURCE_COVERAGE_PASS + ERA_STYLE_PASS + GENDER_LOCK_PASS + FLESH_REBUILD_PASS + POLISH_GATE + POWER_SYSTEM_PASS + ZERO_CHINESE_PASS
จึงส่งเป็นฉบับสมบูรณ์

หากมี paywall กำหนด: rose paywall set [N]  (N = เลขตอนสุดท้ายของโซนฟรี)
```
