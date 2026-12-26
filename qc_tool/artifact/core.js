// ตรรกะหลักของหน้า "ชุดคำสั่งเสริมแต่งนิยาย" (พอร์ตจาก qc_tool/enhance.py และ sample.from_text)
// ไม่มีการเรียกเครือข่ายในไฟล์นี้ ทดสอบด้วย node ได้: node qc_tool/artifact/test_core.js
(function (root) {
  // หัวตอน: "第12章 ชื่อ", "第十二章 ชื่อ", ไฟล์ Zongheng "第一卷 第1章 ชื่อ" / "第1章：ชื่อ" และ "番外 ชื่อ"
  const CH_RE = /\n((?:第[\d零一二三四五六七八九十百千两]+卷[ \t\u3000]*)?第\s*(?:\d+\s*章[^\n]{0,60}|[零一二三四五六七八九十百千两]+\s*章(?:[ \t\u3000][^\n]{0,60})?)|番外[^\n。，！？]{0,30})[ \t]*\n/;
  const NOTE_RE = /求(?:票|月票|推荐|打赏|书架|五星|好评|收藏)|加更|请假|作者有话|感谢.{0,10}(?:打赏|礼物)|催更|断更|宝子们/;
  const AUTHOR_TAIL_RE = /(?:\n|^)\s*[【\[（(][^\n]{0,300}[】\]）)]\s*$/;
  const RISK_WORDS = ["凌迟", "竹签", "活埋", "剥皮", "人皮", "分尸", "肢解", "五马分尸", "砍头", "斩首",
    "自杀", "跳楼", "割腕", "拐卖", "人贩", "强暴", "侵犯", "下药", "床照",
    "小鬼子", "鬼子", "日本鬼", "棒子", "割委会", "红卫兵", "批斗", "文革",
    "屎", "贱人", "婊"];
  const NOT_NAMES = new Set(("任务 任何 闻言 方向 方面 方法 方便 高兴 高声 马上 马车 向前 向着 于是 林子 石头 江湖 金色 白色 云层 云朵 " +
    "龙头 钱包 钱了 钱的 钱呢 钱啊 许多 许久 周围 叶子 黄色 白天 白了 常常 江边 孙女 孙子 毛巾 程度 苏醒 汤药 向来 戴着 严肃 严重 龚 " +
    "温柔 孔雀 段时间 雷声 史上 陆续 安静 齐齐 齐声 齐了 唐突 田里 田地 夏天 秦岭 顾不上 邵 武功").split(" "));
  const SURNAMES = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董袁潘于蒋蔡余杜叶程苏" +
    "魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚" +
    "邵万钱严覃武戴莫孔向汤齐柳乔庄闻萧裴楚洛凌苗云";
  const NAME_RE = new RegExp("(?:欧阳|上官|司马|诸葛|慕容|[" + SURNAMES + "])[\\u4e00-\\u9fa5]{1,2}(?=[说道笑问喊叫：，。！？的看点想听走])", "g");
  // สถานที่/องค์กร/ตำแหน่ง: คำนำหน้า 1–4 ตัว + คำลงท้าย
  const PLACE_RE = /[\u4e00-\u9fa5]{1,4}(?:村|镇|县|市|城|府|宗|派|殿|阁|厂|局|集团|公司|医院|大学|学院|中学|小学|部队|军区|大院|胡同|岛|峰|谷|山庄|酒楼|食肆|铺子|学府|书院|商会|王朝|帝国)/g;
  const TITLE_RE = /(?:[王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董袁潘于蒋蔡余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫孔向汤齐柳乔庄闻萧裴楚洛凌苗云])(?:主任|团长|营长|连长|师长|首长|厂长|局长|县长|书记|队长|老师|师傅|医生|大夫|教授|总|董|少|爷|大人|公子|小姐|夫人|姑娘|婶|嫂|叔|伯|奶奶|爷爷|大娘|大爷|老太)/g;
  const BAD_HEAD = /^[这那一个了的在是也就都还又把被给让和与跟对向从到说看想去来上下里外大小几些每某该此其有没不]/;
  const SEGMENTS = 20, EARLY_END = 30;
  const PUNCHY = new Set(["บทพูด", "คำถาม", "ค้าง", "อุทาน", "ประโยคสั้น"]);

  const r2 = x => Math.round(x * 100) / 100;
  const r1 = x => Math.round(x * 10) / 10;
  const bare = t => t.replace(/^(?:第\S+?卷\s*)?第\s*\S+?章[：:\s]*/, "");
  const count = (t, w) => t.split(w).length - 1;

  // ---------- อ่านไฟล์ ----------
  function decode(buf) {
    const u8 = new Uint8Array(buf);
    if (u8[0] === 0xff && u8[1] === 0xfe) return new TextDecoder("utf-16le").decode(u8);
    if (u8[0] === 0xfe && u8[1] === 0xff) return new TextDecoder("utf-16be").decode(u8);
    try { return new TextDecoder("utf-8", { fatal: true }).decode(u8).replace(/^\uFEFF/, ""); }
    catch (e) { return new TextDecoder("gb18030").decode(u8); }
  }

  function meta(head, key) {
    const m = head.match(new RegExp(key + "：\\s*(.*)"));
    return m ? m[1].trim() : "";
  }

  function parse(raw, filename) {
    const src = raw.replace(/\r\n?/g, "\n");
    const parts = ("\n" + src).split(CH_RE);
    const head = parts[0], titles = [], texts = [];
    for (let i = 1; i < parts.length; i += 2) {
      let body = (parts[i + 1] || "").replace(/章节更新时间：.*\n?/g, "");
      body = body.replace(/\n\s*\n+/g, "\n").trim();
      titles.push(parts[i].trim());
      texts.push(body);
    }
    if (!titles.length) throw new Error("ไม่พบหัวตอนแบบ “第1章” ในไฟล์ แบ่งตอนไม่ได้");
    const m = head.match(/【简介】\s*([\s\S]*?)(?:\n[—\-=]{8,}|$)/);
    // ไฟล์ Zongheng ไม่มี "书名：" แต่บรรทัดแรกคือชื่อเรื่อง และใช้ "Author: ..."
    const first = (head.split("\n").map(x => x.trim()).find(Boolean) || "");
    const firstOk = first.length <= 60 && !/[：:]/.test(first) ? first : "";
    const enAuthor = (head.match(/Author:\s*(.*)/i) || [])[1] || "";
    return {
      title: meta(head, "书名") || firstOk || (filename || "").replace(/\.txt$/i, "") || "ไม่ทราบชื่อ",
      author: meta(head, "作者") || enAuthor.trim(),
      abstract: m ? m[1].trim() : "",
      titles, texts,
    };
  }

  // ---------- สถิติ ----------
  function stripTail(text) {
    let t = text.replace(/\s+$/, "");
    for (let k = 0; k < 3; k++) {
      const m = t.match(AUTHOR_TAIL_RE);
      if (!m) break;
      t = t.slice(0, m.index).replace(/\s+$/, "");
    }
    const lines = t.split("\n");
    while (lines.length > 1 && NOTE_RE.test(lines[lines.length - 1])) lines.pop();
    return lines.join("\n").replace(/\s+$/, "");
  }

  function endingType(text) {
    const t = stripTail(text);
    const last = t ? t.split("\n").pop().trim() : "";
    const tail = last.slice(-40);
    if (!last) return "ว่าง";
    if (/[”」』]$/.test(last)) return "บทพูด";
    if (tail.includes("？") || last.endsWith("?")) return "คำถาม";
    if (last.endsWith("…")) return "ค้าง";
    if (/[！!]$/.test(last)) return "อุทาน";
    if ([...last].length <= 20) return "ประโยคสั้น";
    return "บรรยาย";
  }

  function titleWords(titles) {
    const c = new Map();
    for (let t of titles) {
      t = bare(t).replace(/[（(]?[一二三四五六七八九十\d]+[）)]?$/, "");
      for (let k = 0; k < t.length - 1; k++) {
        const bg = t.slice(k, k + 2);
        if (/^[\u4e00-\u9fa5]{2}$/.test(bg)) c.set(bg, (c.get(bg) || 0) + 1);
      }
    }
    return [...c].sort((a, b) => b[1] - a[1]).slice(0, 4).filter(x => x[1] >= 3).map(x => x[0]);
  }

  function profile(nv) {
    const n = nv.titles.length;
    const st = nv.texts.map((t, i) => {
      const len = t.replace(/\s/g, "").length || 1;
      return { idx: i, chars: len, dq: count(t, "“") / len * 1000, ending: endingType(t), note: NOTE_RE.test(t) };
    });
    const earlyN = Math.min(n, Math.max(10, Math.min(EARLY_END, Math.floor(n / 10) || 1)));
    const early = st.slice(0, earlyN);
    const avg = (a, f) => a.reduce((s, x) => s + f(x), 0) / a.length;
    const baseDq = avg(early, s => s.dq) || 1;
    const basePunch = avg(early, s => PUNCHY.has(s.ending) ? 1 : 0) || 0.01;
    const segs = [];
    for (let k = 0; k < SEGMENTS; k++) {
      const a = Math.floor(n * k / SEGMENTS), b = Math.floor(n * (k + 1) / SEGMENTS);
      if (b <= a) continue;
      const part = st.slice(a, b);
      const dq = avg(part, s => s.dq), punch = avg(part, s => PUNCHY.has(s.ending) ? 1 : 0);
      const score = 0.5 * Math.min(dq / baseDq, 1.5) + 0.5 * Math.min(punch / basePunch, 1.5);
      segs.push({
        from: a + 1, to: b, dq: r1(dq), dqVs: r2(dq / baseDq), punch: r2(punch), punchVs: r2(punch / basePunch),
        notes: part.filter(s => s.note).length, avgChars: Math.round(avg(part, s => s.chars)),
        repeats: titleWords(nv.titles.slice(a, b)), score: r2(score),
      });
    }
    const later = segs.filter(s => s.from > earlyN);
    let flat = [...later].sort((x, y) => x.score - y.score).slice(0, 6);
    flat = (flat.filter(s => s.score < 0.95).length ? flat.filter(s => s.score < 0.95) : flat.slice(0, 3))
      .sort((x, y) => x.from - y.from);

    const cnt = new Map();
    for (const t of nv.texts) for (const m of t.matchAll(NAME_RE)) cnt.set(m[0], (cnt.get(m[0]) || 0) + 1);
    const names = [...cnt].sort((a, b) => b[1] - a[1]).slice(0, 110)
      .filter(([k, v]) => v >= 8 && !NOT_NAMES.has(k)).slice(0, 70)
      .map(([k, v]) => [k, v, nv.texts.findIndex(t => t.includes(k)) + 1]);

    // ผู้สมัครอภิธานศัพท์ทั้งเรื่อง (ถึงตอนจบ): ชื่อคน + คำเรียก/ตำแหน่ง + สถานที่/องค์กร
    const tally = (re, min, top, kind) => {
      const c = new Map();
      for (const t of nv.texts) for (const m of t.matchAll(re)) c.set(m[0], (c.get(m[0]) || 0) + 1);
      return [...c].filter(([k, v]) => v >= min && !NOT_NAMES.has(k) && !(kind === "place" && BAD_HEAD.test(k)))
        .sort((a, b) => b[1] - a[1]).slice(0, top).map(([k, v]) => ({ term: k, count: v, kind }));
    };
    const seen = new Set(), terms = [];
    for (const x of [...tally(NAME_RE, 4, 170, "name"), ...tally(TITLE_RE, 6, 50, "title"), ...tally(PLACE_RE, 5, 60, "place")]) {
      if (seen.has(x.term)) continue;
      seen.add(x.term);
      let first = -1, last = -1;
      for (let i = 0; i < n; i++) if (nv.texts[i].includes(x.term)) { if (first < 0) first = i; last = i; }
      if (first < 0) continue;
      const t = nv.texts[first], at = t.indexOf(x.term);
      x.first = first + 1; x.last = last + 1;
      x.ctx = t.slice(Math.max(0, at - 28), at + x.term.length + 28).replace(/\s+/g, " ");
      terms.push(x);
    }
    terms.sort((a, b) => a.first - b.first || b.count - a.count);

    const risks = [];
    for (const w of RISK_WORDS) {
      const per = nv.texts.map((t, i) => [i + 1, count(t, w)]).filter(p => p[1]);
      if (per.length) {
        const top = [...per].sort((a, b) => b[1] - a[1]).slice(0, 6).map(p => p[0]).sort((a, b) => a - b);
        risks.push([w, per.reduce((s, p) => s + p[1], 0), top]);
      }
    }
    risks.sort((a, b) => b[1] - a[1]);
    return { chapters: n, earlyN, stats: st, segments: segs, flat, names, terms, risks,
             noteChapters: st.filter(s => s.note).map(s => s.idx + 1) };
  }

  // ---------- ข้อความที่ส่งให้ Claude ----------
  function clip(t, a, b) {
    t = t.replace(/\n+/g, "\n").trim();
    b = b || 0;
    if (t.length <= a + b + 20) return t;
    return t.slice(0, a) + (b ? "\n……\n" + t.slice(-b) : "……");
  }

  const SYSTEM = `คุณเป็นบรรณาธิการนิยายแปลจีน-ไทยที่ทำ "ชุดคำสั่งเสริมแต่งเฉพาะเรื่อง" ให้ทีมแปลและ AI เกลาภาษา
ใช้คู่กับชุดคำสั่ง QC บรรณาธิการหลักของทีม ชุดคำสั่งนี้ต้องบอกว่าเรื่องนี้ "สนุกด้วยวิธีไหน" และ "ตอนหลังที่แผ่วต้องแก้อย่างไร"

หลักคิดของทีม (สำคัญที่สุด):
- ตอนแรก ๆ ของนิยายมักสนุกที่สุด ให้สกัดวิธีเล่า วิธีดึงอารมณ์ วิธีปิดท้ายตอน มุกประจำ และน้ำเสียงตัวละคร
  จากตอนแรก ๆ ของเรื่องนี้เอง (DNA ของเรื่อง) แล้วเอาไปใช้แก้ช่วงหลังที่แผ่ว ไม่ใช่ใช้สูตรสำเร็จจากเรื่องอื่น
- ห้ามดึงหรือย้ายเนื้อหาข้ามตอนเด็ดขาด เช่น ท้ายตอน 1 แผ่วก็ห้ามเอาเนื้อหาตอน 2 มาใส่ ต้องแก้ด้วยวัตถุดิบในตอน 1 เท่านั้น
- ห้ามเฉลยหรือบอกใบ้สิ่งที่ยังไม่เกิดในตอนนั้นทุกรูปแบบ
- ห้ามใช้แพทเทิร์นการเสริมแบบเดียวซ้ำ ๆ ทุกตอน วิธีเสริมต้องมาจากเนื้อหาของตอนนั้นและหมุนเวียนหลายแบบ
- ปรับโครงย่อยภายในตอนได้ตามเหมาะสม (สลับลำดับย่อหน้าในตอนเดียวกัน ย่อฉากที่ซ้ำ เปลี่ยนจุดเน้น)
  แต่ห้ามเปลี่ยนเหตุการณ์หลัก ผลลัพธ์ ใครรู้อะไรเมื่อไหร่ และความสัมพันธ์หลัก

กติกาการเขียนผลลัพธ์:
- ภาษาไทยทั้งหมด ยกเว้นช่อง source ของอภิธานศัพท์ที่ต้องเป็นคำจีนต้นฉบับ
- ห้ามแต่งเหตุการณ์ที่ไม่มีในข้อมูล ถ้าข้อมูลไม่พอให้บอกในช่อง limitations
- ชื่อคนให้ถอดเสียงจากจีนกลางเป็นไทยแบบอ่านง่าย คงที่ตลอดเรื่อง แยก "ตำแหน่ง/คำเรียก" ออกจาก "ชื่อ"`;

  function headLines(nv, p, target, paywall) {
    return [`ชื่อเรื่อง: ${nv.title}`, `ผู้เขียน: ${nv.author || "-"}`, `จำนวนตอน: ${p.chapters}`,
      `เว็บที่จะลง: ${target}`, `ตอนแรกที่ติดเหรียญ: ${paywall || "ยังไม่กำหนด"}`, "",
      "คำโปรยต้นฉบับ:", nv.abstract || "-", ""];
  }

  function sampledTitles(nv, p, max) {
    const step = Math.max(1, Math.floor(p.chapters / max));
    const L = [];
    for (let i = 0; i < p.chapters; i += step) L.push(`${i + 1}. ${bare(nv.titles[i])}`);
    return L;
  }

  const GLOSS_KINDS = "ตัวละคร, คำเรียก/ตำแหน่ง, สถานที่/องค์กร, ศัพท์เฉพาะ, ของวิเศษ/พลัง";

  function promptG(nv, p, target, paywall) {
    const L = [SYSTEM, "",
      "งานส่วนที่ 1 จาก 3: ทำอภิธานศัพท์ครอบคลุมทั้งเรื่องตั้งแต่ตอนแรกจนถึงตอนจบ (รวมตอนพิเศษ)",
      "- ใช้รายการคำที่สคริปต์สแกนจากทุกตอนด้านล่าง (บางคำอาจไม่ใช่ชื่อหรือเป็นคำขาด/เกิน ให้คัดออกหรือรวมเอง เช่น 林见疏/见疏 เป็นคนเดียวกัน)",
      "- ต้องมีตัวละครทุกตัวที่มีบทจริง แม้จะโผล่ครั้งแรกช่วงกลางหรือท้ายเรื่อง และตัวละครในตอนพิเศษ ห้ามหยุดแค่ช่วงต้น",
      "- ใส่คำเรียก/ตำแหน่งที่ใช้บ่อย สถานที่และองค์กรสำคัญ ศัพท์เฉพาะของเรื่อง (อาหาร วิชา ของวิเศษ ยศ ฯลฯ) ที่ต้องแปลให้คงที่",
      "- จำนวนรายการตามขนาดเรื่อง: ปกติ 60–150 รายการ เรื่องยาวหรือตัวละครเยอะได้ถึง 200",
      `- kind ต้องเป็นคำใดคำหนึ่ง: ${GLOSS_KINDS}`,
      "- first_chapter = เลขตอนที่เจอครั้งแรก (ใช้ค่าจากรายการ) ; note = เพศ อายุ/วัย ความสัมพันธ์กับตัวเอก ฐานะ และถ้าบทบาทเปลี่ยน ให้บอกสั้น ๆ ว่าเปลี่ยนช่วงไหน โดยห้ามเฉลยปมด้วยคำที่ทำให้ผู้แปลเผลอใส่ล่วงหน้า",
      "- ชื่อไทยของคนในตระกูลเดียวกันต้องใช้แซ่ถอดเสียงแบบเดียวกัน; ชื่อเล่น/ชื่อย่อ ให้ใส่เป็นรายการแยกและบอกใน note ว่าเป็นใคร",
      "",
      "ตอบเป็น JSON object เดียว ไม่มีข้อความอื่น รูปแบบ:",
      '{"glossary":[{"source":"唐念念","thai":"ถังเนี่ยนเนี่ยน","kind":"ตัวละคร","first_chapter":1,"note":"หญิง 20 ปี นางเอก ..."}],"glossary_notes":"ข้อสังเกตเรื่องการถอดเสียง/คำที่ต้องระวัง"}',
      "", "===== ข้อมูล =====", ...headLines(nv, p, target, paywall),
      "## คำที่สแกนจากทุกตอน เรียงตามตอนที่เจอครั้งแรก (คำ ×จำนวนครั้ง ตอนแรก→ตอนสุดท้ายที่เจอ | บริบทตอนแรกที่เจอ)"];
    for (const x of p.terms) L.push(`${x.term} ×${x.count} ${x.first}→${x.last} | ${x.ctx}`);
    const max = 1000, step = Math.max(1, Math.ceil(p.chapters / max));
    L.push("", `## ชื่อตอน${step > 1 ? ` (ทุก ${step} ตอน)` : "ทุกตอน"}`);
    for (let i = 0; i < p.chapters; i += step) L.push(`${i + 1}. ${bare(nv.titles[i])}`);
    return L.join("\n");
  }

  const dnaLines = (a, gags) => a.placeholder
    ? ["«วางผลลัพธ์ JSON ของขั้นที่ 2 ตรงนี้ (ส่วน story_core_th, dna, hooks" + (gags ? ", running_gags" : "") + ")»"]
    : [`เรื่องนี้ขายอะไร: ${a.story_core_th}`,
      ...a.dna.map(x => `${x.code} ${x.name}: ${x.how_th}`),
      ...a.hooks.map(h => `${h.code} ${h.name}: ${h.how_th} (ใช้เมื่อ ${h.use_when})`),
      ...(gags ? a.running_gags.map(g => `มุกประจำ: ${g.gag}`) : [])];

  function promptA(nv, p, target, paywall, g) {
    const names = g && g.placeholder
      ? ["## ชื่อไทยที่กำหนดแล้วในอภิธานศัพท์ (ต้องใช้ตามนี้ทุกที่)", "«วางรายการ จีน=ไทย จากผลลัพธ์ขั้นที่ 1 ตรงนี้ (ไม่มีก็ลบหัวข้อนี้ได้)»", ""]
      : g && g.glossary.length
      ? ["## ชื่อไทยที่กำหนดแล้วในอภิธานศัพท์ (ต้องใช้ตามนี้ทุกที่)", g.glossary.slice(0, 120).map(x => `${x.source}=${x.thai}`).join(", "), ""] : [];
    const L = [SYSTEM, "",
      "งานส่วนที่ 2 จาก 3: อ่านข้อมูลช่วงต้นเรื่องด้านล่าง แล้วทำน้ำเสียง DNA ความสนุก และคลังฮุกท้ายตอน (อภิธานศัพท์ทำแล้ว ไม่ต้องทำซ้ำ)",
      "- ทุกเทคนิคใน dna และ hooks ต้องอ้างเลขตอนช่วงต้นที่เป็นตัวอย่างจริงจากข้อมูล และเล่าตัวอย่างเป็นภาษาไทยสั้น ๆ",
      "- hooks อย่างน้อย 6 แบบที่ต่างกันจริง มาจากวิธีที่นักเขียนเรื่องนี้ใช้ในตอนแรก ๆ; dna 5–8 ข้อ",
      "- voices 4–10 ตัวละครหลัก; running_gags 0–6; thai_title_ideas 3–5 ชื่อ",
      "",
      "ตอบเป็น JSON object เดียว ไม่มีข้อความอื่น รูปแบบ:",
      '{"thai_title_ideas":["..."],"story_core_th":"เรื่องนี้ขายอะไร ผู้อ่านมาอ่านเพราะอะไร 2-3 ประโยค",' +
      '"voices":[{"character":"","self_pronoun":"","address_others":"","tone":"","sample_th":""}],' +
      '"narration":{"pov":"","register":"","humor_style":"","rhythm":""},' +
      '"dna":[{"code":"D1","name":"","how_th":"","examples":[{"chapter":1,"what_th":""}]}],' +
      '"hooks":[{"code":"H1","name":"","how_th":"","example":{"chapter":2,"what_th":""},"use_when":""}],' +
      '"running_gags":[{"gag":"","first_chapter":3,"reuse_th":""}]}',
      "", "===== ข้อมูล =====", ...headLines(nv, p, target, paywall), ...names,
      "## ชื่อที่ปรากฏบ่อย (ชื่อ ×จำนวนครั้ง @ตอนแรกที่เจอ)",
      p.names.map(([a, b, c]) => `${a}×${b}@${c}`).join(", ") || "-", "",
      "## ชื่อตอน (สุ่มทุกช่วง)", ...sampledTitles(nv, p, 80), "",
      "## ตอนแรก ๆ (ต้นแบบความสนุกของเรื่องนี้) ตอน 1–3 (ตัดยาว)"];
    for (let i = 0; i < Math.min(3, p.chapters); i++)
      L.push(`===== ตอนที่ ${i + 1}: ${nv.titles[i]} =====`, clip(nv.texts[i], 3500));
    L.push("", `## ท้ายตอนของตอน 4–${p.earlyN} (ดูวิธีปิดตอนและดึงอารมณ์ของนักเขียนเอง)`);
    for (let i = 3; i < p.earlyN; i++) {
      const t = stripTail(nv.texts[i]);
      L.push(`[ตอน ${i + 1} | ${nv.titles[i]} | ปิดแบบ ${p.stats[i].ending}] …${t.slice(-260).replace(/\n/g, " ")}`);
    }
    return L.join("\n");
  }

  function promptB(nv, p, target, paywall, a) {
    const L = [SYSTEM, "",
      "งานส่วนที่ 3 จาก 3: ทำแผนที่ช่วงแผ่วและใบสั่งแก้ คำเสี่ยง การเก็บกวาด การตัด/รวมตอน และจุดติดเหรียญ",
      "- ช่วงแผ่ว: ใช้สถิติเป็นสัญญาณเบื้องต้น แต่ตัดสินจากตัวอย่างเนื้อหาและชื่อตอนด้วย ช่วงต้นเรื่องที่สนุกไม่ต้องใส่; zones 3–8 ช่วง",
      "- ใบสั่งแก้ของแต่ละช่วงต้องต่างกันตามปัญหาของช่วงนั้น และระบุรหัส DNA/ฮุกที่ใช้ (ห้ามทุกช่วงใช้ชุดเดียวกัน) ใช้ได้เฉพาะรหัสในรายการด้านล่าง",
      "- คำเสี่ยง: เสนอทางแก้ที่ยังรักษาเนื้อเรื่อง เช่น ลดรายละเอียด ตัดภาพ หรือใช้คำกลาง",
      "- cleanup = สิ่งที่ต้องลบหรือแก้ในไฟล์ (โน้ตนักเขียน ขอโหวต ฯลฯ); cut_merge เสนอเฉพาะที่จำเป็นจริง และห้ามย้ายเนื้อหาข้ามตอน",
      "",
      "ตอบเป็น JSON object เดียว ไม่มีข้อความอื่น รูปแบบ:",
      '{"zones":[{"range":"290–390","symptom":"","cause":"","prescription":["ขั้นตอนแก้ 1","ขั้นตอนแก้ 2"],"use_dna":["D2"],"rotate_hooks":["H3","H5"],"avoid":"สิ่งที่ห้ามทำในช่วงนี้"}],' +
      '"risk_edits":[{"item":"","chapters":"","action":"","replacement_th":""}],"cleanup":[""],' +
      '"cut_merge":[{"range":"","action":"","reason":""}],"paywall_advice":"","limitations":""}',
      "", "===== DNA และคลังฮุกที่สกัดจากตอนแรก ๆ แล้ว (ใช้รหัสเหล่านี้) =====",
      ...dnaLines(a, true),
      "", "===== ข้อมูล =====", ...headLines(nv, p, target, paywall),
      `## สถิติทุก 5% ของเรื่อง เทียบกับช่วงต้นเรื่อง (ตอน 1–${p.earlyN})`,
      "(dq = บทพูดต่อ 1,000 ตัวอักษร, punchy = สัดส่วนตอนที่ปิดท้ายด้วยบทพูด/คำถาม/อุทาน/ประโยคสั้น, score < 1 = ต่ำกว่าช่วงต้นเรื่อง)"];
    for (const s of p.segments)
      L.push(`- ตอน ${s.from}–${s.to}: dq ${s.dq} (${s.dqVs}x) punchy ${s.punch} (${s.punchVs}x) โน้ตนักเขียน ${s.notes} ` +
        `ยาวเฉลี่ย ${s.avgChars} ชื่อตอนซ้ำ ${s.repeats.join(",") || "-"} score ${s.score}`);
    L.push("", `ตอนที่มีโน้ตนักเขียน (${p.noteChapters.length} ตอน): ${p.noteChapters.slice(0, 80).join(", ")}`,
      "", "## คำเสี่ยงที่พบ (คำ ×จำนวนครั้ง : ตอนที่เจอบ่อย)",
      ...(p.risks.length ? p.risks.map(([w, c, ch]) => `- ${w} ×${c} : ${ch.join(", ")}`) : ["- ไม่พบ"]),
      "", "## ชื่อตอนทั้งเรื่อง (สุ่มทุกช่วง)", ...sampledTitles(nv, p, 160),
      "", "## ตัวอย่างตลอดเรื่องหลังช่วงต้น (ต้นตอน + ท้ายตอน) ช่วงที่สถิติต่ำได้ตัวอย่างมากกว่า");
    const flatFrom = new Set(p.flat.map(s => s.from));
    for (const s of p.segments) {
      if (s.to <= p.earlyN) continue;
      const a0 = Math.max(s.from - 1, p.earlyN), b0 = s.to - 1, low = flatFrom.has(s.from);
      const picks = low ? [...new Set([a0 + Math.floor((b0 - a0) / 4), a0 + Math.floor((b0 - a0) * 3 / 4)])].sort((x, y) => x - y)
        : [a0 + Math.floor((b0 - a0) / 2)];
      L.push(`### ตอน ${s.from}–${s.to} (score ${s.score}${low ? " สถิติต่ำ" : ""})`);
      for (const i of picks) {
        const t = stripTail(nv.texts[i]);
        L.push(`===== ตอนที่ ${i + 1}: ${nv.titles[i]} | ปิดแบบ ${p.stats[i].ending} =====`, low ? clip(t, 600, 350) : clip(t, 300, 250));
      }
    }
    return L.join("\n");
  }

  // ---------- ตรวจรูปผลลัพธ์ ----------
  const S = v => (v == null ? "" : String(v));
  const A = v => (Array.isArray(v) ? v : []);
  const O = v => (v && typeof v === "object" && !Array.isArray(v) ? v : {});
  const ex = e => ({ chapter: S(O(e).chapter), what_th: S(O(e).what_th) });

  function normG(d) {
    d = O(d);
    const num = v => { const m = S(v).match(/\d+/); return m ? +m[0] : 0; };
    const seen = new Set();
    const glossary = A(d.glossary).map(g => ({ source: S(O(g).source).trim(), thai: S(O(g).thai).trim(), kind: S(O(g).kind),
      first_chapter: num(O(g).first_chapter), note: S(O(g).note) }))
      .filter(g => g.source && g.thai && !seen.has(g.source) && seen.add(g.source))
      .sort((a, b) => (a.first_chapter || 1e9) - (b.first_chapter || 1e9));
    return { glossary, glossary_notes: S(d.glossary_notes) };
  }

  function normA(d) {
    d = O(d);
    const n = O(d.narration);
    return {
      thai_title_ideas: A(d.thai_title_ideas).map(S), story_core_th: S(d.story_core_th),
      glossary: A(d.glossary).map(g => ({ source: S(g.source), thai: S(g.thai), kind: S(g.kind), note: S(g.note) })),
      voices: A(d.voices).map(v => ({ character: S(v.character), self_pronoun: S(v.self_pronoun),
        address_others: S(v.address_others), tone: S(v.tone), sample_th: S(v.sample_th) })),
      narration: { pov: S(n.pov), register: S(n.register), humor_style: S(n.humor_style), rhythm: S(n.rhythm) },
      dna: A(d.dna).map(x => ({ code: S(x.code), name: S(x.name), how_th: S(x.how_th), examples: A(x.examples).map(ex) })),
      hooks: A(d.hooks).map(h => ({ code: S(h.code), name: S(h.name), how_th: S(h.how_th), example: ex(h.example), use_when: S(h.use_when) })),
      running_gags: A(d.running_gags).map(g => ({ gag: S(g.gag), first_chapter: S(g.first_chapter), reuse_th: S(g.reuse_th) })),
    };
  }

  function normB(d) {
    d = O(d);
    return {
      zones: A(d.zones).map(z => ({ range: S(z.range), symptom: S(z.symptom), cause: S(z.cause),
        prescription: A(z.prescription).map(S), use_dna: A(z.use_dna).map(S), rotate_hooks: A(z.rotate_hooks).map(S), avoid: S(z.avoid) })),
      risk_edits: A(d.risk_edits).map(r => ({ item: S(r.item), chapters: S(r.chapters), action: S(r.action), replacement_th: S(r.replacement_th) })),
      cleanup: A(d.cleanup).map(S).filter(Boolean),
      cut_merge: A(d.cut_merge).map(c => ({ range: S(c.range), action: S(c.action), reason: S(c.reason) })).filter(c => c.range || c.action),
      paywall_advice: S(d.paywall_advice), limitations: S(d.limitations),
    };
  }


  // ---------- ส่วนที่ 4: ไต่ระดับก่อนติดเหรียญ ----------
  const RAMP_N = 10;
  const rampRange = (p, paywall) => {
    if (!paywall || paywall < 2 || paywall > p.chapters) return null;
    return { from: Math.max(1, paywall - RAMP_N), last: paywall - 1, gate: paywall, paidTo: Math.min(p.chapters, paywall + 3) };
  };

  function promptC(nv, p, target, paywall, a, b) {
    const r = rampRange(p, paywall);
    const ch = (i, head, tail) => {
      const t = stripTail(nv.texts[i - 1]), st = p.stats[i - 1];
      return `[ตอน ${i} | ${nv.titles[i - 1]} | ${t.length} ตัวอักษร | ปิดแบบ ${st.ending}]\nต้นตอน: ${t.slice(0, head).replace(/\n/g, " ")}\n…ท้ายตอน: ${t.slice(-tail).replace(/\n/g, " ")}`;
    };
    const L = [SYSTEM, "",
      `งานส่วนที่ 4 จาก 4: วางแผน "ไต่ระดับก่อนติดเหรียญ" ให้คนอ่านค้างและยอมจ่ายตั้งแต่ตอน ${paywall} (ตอนฟรีสุดท้ายคือตอน ${r.last})`,
      `- ramp: ทุกตอนตั้งแต่ ${r.from} ถึง ${r.last} ต้องมีหนึ่งรายการ ความเข้มข้นต้องไต่ขึ้นเป็นลำดับ (ตอนท้ายสุดสูงสุด) แต่แต่ละตอนต้องมีจังหวะต่างกัน ห้ามหน้าตาเดียวกันทุกตอน`,
      "- แต่ละตอนระบุ: ตอนนี้แรงดึงเป็นอย่างไรจากเนื้อหาจริง, ต้องเพิ่มอะไร (ลำดับขั้นตอนแก้ที่ลงมือทำได้ทันทีโดยใช้วัตถุดิบในตอนนั้น), ท้ายตอนปิดแบบรหัสฮุกใด (ใช้เฉพาะรหัสในรายการ ห้ามรหัสเดียวกันติดกัน 2 ตอน)",
      `- gate: ออกแบบท้ายตอน ${r.last} ให้ค้างที่สุดจากเหตุการณ์ที่มีในตอนนั้นจริง ให้ 3 ทางเลือก (ต่างกัน) พร้อมบอกว่าทำไมคนอ่านถึงอยากกดจ่ายเพื่ออ่านตอนต่อไป`,
      `- paid_open: ตอน ${paywall} ถึง ${r.paidTo} (ถ้ามีในไฟล์) ต้องไม่ทำให้คนที่เพิ่งจ่ายเสียใจ ระบุจุดที่ต้องให้รางวัลความอยากรู้ก่อนแล้วค่อยเปิดปมใหม่`,
      "- กฎเหล็ก: ห้ามเฉลยและห้ามบอกใบ้ว่าคำตอบคืออะไร, ห้ามดึงเนื้อหาตอนถัดไปมาใส่ตอนก่อนหน้า, ห้ามเฉลยด้วยประโยคแบบ \"ใครจะรู้ว่า…\", ห้ามสร้างปมที่ตอนต่อไปไม่ได้ตอบ (หลอกล่อให้จ่ายแล้วผิดหวัง)",
      "- ปรับได้เฉพาะวิธีเล่า จังหวะ ลำดับภาพ และบทพูดภายในตอนนั้น ห้ามเพิ่มเหตุการณ์ใหม่ที่ไม่มีในข้อมูล ถ้าตอนไหนวัตถุดิบไม่พอให้บอกตรง ๆ ในช่อง note",
      "",
      "ตอบเป็น JSON object เดียว ไม่มีข้อความอื่น รูปแบบ:",
      '{"ramp_summary":"ภาพรวมเส้นความเข้มข้นที่ควรเป็น 2-3 ประโยค","ramp":[{"chapter":41,"now":"","add":["ขั้นตอน 1","ขั้นตอน 2"],"end_hook":"H3","end_hook_how":"","intensity":"1-10","avoid":"","note":""}],' +
      '"gate":{"chapter":' + r.last + ',"diagnosis":"","options":[{"name":"","cliff_how":"","why_pay":"","avoid":""}],"pick":"ทางเลือกที่แนะนำ"},' +
      '"paid_open":[{"chapter":' + paywall + ',"payoff":"","next_question":"","avoid":""}]}',
      "", "===== DNA และคลังฮุก (ใช้รหัสเหล่านี้) =====",
      ...dnaLines(a, false),
      "", "===== ข้อมูล =====", ...headLines(nv, p, target, paywall),
      "## ชื่อตอนก่อนติดเหรียญ (บริบทเรื่อง)"];
    for (let i = Math.max(1, r.from - 20); i <= r.last; i++) L.push(`- ${i}. ${bare(nv.titles[i - 1])} (ปิดแบบ ${p.stats[i - 1].ending})`);
    L.push("", `## ตอน ${r.from}–${r.last}: ต้นตอนและท้ายตอนจริง (ตอน ${r.last} ให้ท้ายตอนยาวขึ้น)`);
    for (let i = r.from; i <= r.last; i++) L.push(ch(i, 260, i === r.last ? 900 : 420), "");
    if (r.gate <= p.chapters) {
      L.push(`## ตอน ${r.gate}–${r.paidTo}: ตอนที่ติดเหรียญ (อ่านเพื่อวางแผนเท่านั้น ห้ามย้ายเนื้อหามาใส่ตอนก่อนหน้า)`);
      for (let i = r.gate; i <= r.paidTo; i++) L.push(ch(i, 300, 300), "");
    }
    return L.join("\n");
  }

  function normC(d) {
    d = O(d); const g = O(d.gate);
    return { ramp: {
      summary: S(d.ramp_summary),
      rows: A(d.ramp).map(x => ({ chapter: S(x.chapter), now: S(x.now), add: A(x.add).map(S), end_hook: S(x.end_hook),
        end_hook_how: S(x.end_hook_how), intensity: S(x.intensity), avoid: S(x.avoid), note: S(x.note) })),
      gate: { chapter: S(g.chapter), diagnosis: S(g.diagnosis), pick: S(g.pick),
        options: A(g.options).map(o => ({ name: S(o.name), cliff_how: S(o.cliff_how), why_pay: S(o.why_pay), avoid: S(o.avoid) })) },
      paid_open: A(d.paid_open).map(x => ({ chapter: S(x.chapter), payoff: S(x.payoff), next_question: S(x.next_question), avoid: S(x.avoid) })),
    } };
  }

  function rampMd(rp) {
    const L = ["", "## ไต่ระดับก่อนติดเหรียญ", "", rp.summary, ""];
    L.push("| ตอน | แรงดึงตอนนี้ | ต้องเพิ่ม | ปิดท้าย | ระดับ | ห้าม |", "|---|---|---|---|---|---|");
    for (const x of rp.rows) L.push(`| ${x.chapter} | ${x.now} | ${x.add.map((t, i) => `${i + 1}. ${t}`).join("<br>")} | ${x.end_hook}: ${x.end_hook_how} | ${x.intensity} | ${x.avoid}${x.note ? " · " + x.note : ""} |`);
    L.push("", `### ท้ายตอน ${rp.gate.chapter} (ตอนฟรีสุดท้าย) ให้ค้างที่สุด`, rp.gate.diagnosis, "");
    rp.gate.options.forEach((o, i) => L.push(`${i + 1}. **${o.name}** — ${o.cliff_how}  \n   ทำไมต้องจ่าย: ${o.why_pay}  \n   ห้าม: ${o.avoid}`));
    if (rp.gate.pick) L.push("", `**แนะนำ:** ${rp.gate.pick}`);
    if (rp.paid_open.length) { L.push("", "### ตอนที่ติดเหรียญช่วงแรก (ไม่ให้คนจ่ายแล้วเสียใจ)");
      for (const x of rp.paid_open) L.push(`- **ตอน ${x.chapter}:** ให้รางวัล: ${x.payoff} · เปิดปมต่อ: ${x.next_question} · ห้าม: ${x.avoid}`); }
    return L;
  }


  // ---------- ชุดคำสั่งสำหรับ AI ตัวอื่น ----------
  function packPrompts(nv, p, target, paywall) {
    const ph = { placeholder: true };
    const out = [
      { title: "ขั้นที่ 1: อภิธานศัพท์ทั้งเรื่อง", text: promptG(nv, p, target, paywall) },
      { title: "ขั้นที่ 2: น้ำเสียง DNA และคลังฮุก (ต้องแทนที่ «…» ด้วยผลขั้นที่ 1)", text: promptA(nv, p, target, paywall, ph) },
      { title: "ขั้นที่ 3: แผนที่ช่วงแผ่วและใบสั่งแก้ (ต้องแทนที่ «…» ด้วยผลขั้นที่ 2)", text: promptB(nv, p, target, paywall, ph) },
    ];
    if (rampRange(p, paywall)) out.push({ title: "ขั้นที่ 4: ไต่ระดับก่อนติดเหรียญ (ต้องแทนที่ «…» ด้วยผลขั้นที่ 2)", text: promptC(nv, p, target, paywall, ph, {}) });
    return out;
  }

  function packMarkdown(nv, p, target, paywall) {
    const ps = packPrompts(nv, p, target, paywall);
    const L = [`# ชุดคำสั่งสำหรับ AI ตัวอื่น: ${nv.title}`, "",
      "## วิธีใช้", "",
      "1. เปิดแชทใหม่ใน AI ที่จะใช้ (ควรเป็นรุ่นที่อ่านบริบทยาวได้) วางทีละขั้นตามลำดับ **ขั้นละหนึ่งแชทข้อความ** รอให้ตอบ JSON จนจบก่อนไปขั้นถัดไป",
      "2. ขั้นที่ 2 ขึ้นไปมีข้อความในวงเล็บ «…» ให้แทนที่ด้วยผลลัพธ์ JSON ของขั้นก่อนหน้า (คัดลอกมาทั้งก้อนหรือเฉพาะส่วนที่ระบุ)",
      "3. ถ้า AI ตอบมี ```json ครอบหรือพูดนำหน้า ไม่เป็นไร ตอนนำเข้ากลับเว็บระบบจะดึงเฉพาะ JSON ให้",
      "4. เสร็จแล้วเอาผลของทุกขั้น (วางต่อกันได้เลย) ไปวางในช่อง “นำเข้าผลจาก AI อื่น” ที่หน้าเว็บ จะได้รายงานแบบเดียวกับที่ Claude ทำ และดาวน์โหลด .md ได้",
      "", "ข้อควรระวัง: ชุดนี้ผูกกับไฟล์นิยายและตอนติดเหรียญที่ตั้งไว้ตอนสร้าง ถ้าเปลี่ยนไฟล์หรือตอนติดเหรียญต้องสร้างชุดใหม่", ""];
    ps.forEach((x, i) => L.push("", `# ═══ ${x.title} ═══`, "", "(เริ่มคัดลอกตั้งแต่บรรทัดถัดไป)", "", x.text, "", `(จบ prompt ขั้นที่ ${i + 1})`));
    return L.join("\n");
  }

  // ดึง JSON object ทุกก้อนออกจากข้อความที่ปนกัน (ข้ามส่วนที่ไม่ใช่ JSON, เคารพวงเล็บในสตริง)
  function extractJsons(text) {
    const out = []; let i = 0;
    while (i < text.length) {
      const a = text.indexOf("{", i); if (a < 0) break;
      let depth = 0, inStr = false, esc = false, end = -1;
      for (let k = a; k < text.length; k++) {
        const c = text[k];
        if (inStr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') inStr = false; continue; }
        if (c === '"') inStr = true; else if (c === "{") depth++; else if (c === "}" && --depth === 0) { end = k; break; }
      }
      if (end < 0) break;
      try { const o = JSON.parse(text.slice(a, end + 1)); if (o && typeof o === "object" && !Array.isArray(o)) { out.push(o); i = end + 1; continue; } } catch (e) {}
      i = a + 1;
    }
    return out;
  }

  // รวมผลที่วางมา → {data, missing:[ชื่อขั้นที่ไม่พบ]}
  function mergeImported(text) {
    const objs = extractJsons(text), has = (o, k) => Array.isArray(o[k]) && o[k].length;
    const pick = k => objs.find(o => has(o, k));
    const g = pick("glossary"), a = pick("dna"), b = pick("zones"), c = pick("ramp");
    const miss = [];
    if (!g) miss.push("ขั้นที่ 1 (glossary)"); if (!a) miss.push("ขั้นที่ 2 (dna/hooks)"); if (!b) miss.push("ขั้นที่ 3 (zones)");
    if (!g && !a && !b && !c) return { data: null, missing: miss };
    const ao = a ? normA(a) : normA({}), go = g ? normG(g) : { glossary: [], glossary_notes: "" };
    return { data: Object.assign({}, ao, go, normB(b || {}), c ? normC(c) : {}), missing: miss };
  }

  // ---------- markdown ----------
  const FIXED_RULES = `## กฎเหล็ก (ใช้ทุกตอน ทับทุกคำสั่งอื่น)
1. **ห้ามดึงหรือย้ายเนื้อหาข้ามตอน** ไม่ว่าทิศไหน ท้ายตอนแผ่วแค่ไหนก็ห้ามเอาเนื้อหาตอนถัดไปมาใส่ ให้แก้ด้วยวัตถุดิบในตอนนั้นเท่านั้น
   (ถ้าใช้คู่กับชุดคำสั่ง QC บรรณาธิการ ให้ตั้ง **ตัดตอนใหม่: ปิด** เสมอ และห้ามใช้วิธี A ย้ายรอยตัด)
2. **ห้ามเฉลย ห้ามบอกใบ้ล่วงหน้า** ทุกรูปแบบ ตัวละครรู้ได้เท่าที่รู้ ณ ตอนนั้น ห้ามใช้ประโยคแบบ "ใครจะรู้ว่า…" "ภายหลังจึงรู้ว่า…"
3. **ห้ามแพทเทิร์นเดียวซ้ำ** ฮุกท้ายตอนรหัสเดียวกันห้ามเกิน 2 ตอนติดกัน เทคนิค DNA ต้องหมุนเวียน และต้องเลือกจากเนื้อหาของตอนนั้น ไม่ใช่ใส่สูตรเดิมทุกตอน
4. **ใช้ตอนแรก ๆ ของเรื่องนี้เป็นต้นแบบ** เวลาเกลาช่วงแผ่ว ให้ถามว่า "ถ้าเป็นช่วงต้นเรื่อง นักเขียนจะเล่าฉากนี้อย่างไร" แล้วใช้เทคนิคในหัวข้อ DNA และคลังฮุก
5. **ปรับโครงย่อยได้ภายในตอน** เช่น สลับลำดับย่อหน้า ย่อฉากที่ซ้ำ เปลี่ยนจุดเน้น ยืดจังหวะสะใจ
   แต่ห้ามเปลี่ยนเหตุการณ์หลัก ผลลัพธ์ ใครรู้อะไรเมื่อไหร่ ความสัมพันธ์หลัก และบุคลิกตัวละคร
6. ชื่อ คำเรียก สรรพนาม ต้องตรงอภิธานศัพท์ทุกตอน`;

  const cell = s => S(s).replace(/\|/g, "/").replace(/\n/g, " ");
  const row = a => "| " + a.map(cell).join(" | ") + " |";

  function toMarkdown(nv, p, d, target) {
    const L = [`# ชุดคำสั่งเสริมแต่งเฉพาะเรื่อง — ${nv.title}`, "",
      `ผู้เขียน: ${nv.author || "-"} · ${p.chapters} ตอน · เว็บที่จะลง: ${target}`, "",
      `ชื่อไทยที่เสนอ: ${d.thai_title_ideas.join(" · ")}`, "",
      `**เรื่องนี้ขายอะไร:** ${d.story_core_th}`, "",
      '> วิธีใช้: แนบไฟล์นี้เป็น "อภิธานศัพท์ + ภาคผนวกเฉพาะเรื่อง" คู่กับชุดคำสั่ง QC บรรณาธิการทุกครั้ง แล้วบอกช่วงตอนที่กำลังทำ เพื่อให้ใช้ใบสั่งแก้ของช่วงนั้น',
      "", FIXED_RULES, "", `## อภิธานศัพท์ทั้งเรื่อง (ตอน 1–${p.chapters}, ${d.glossary.length} รายการ เรียงตามตอนที่เจอครั้งแรก)`, "",
      "| ต้นฉบับ | ภาษาไทย | ประเภท | เจอครั้งแรก | หมายเหตุ |", "|---|---|---|---|---|",
      ...d.glossary.map(g => row([g.source, g.thai, g.kind, g.first_chapter ? `ตอน ${g.first_chapter}` : "-", g.note])),
      ...(d.glossary_notes ? ["", `**ข้อควรระวังเรื่องชื่อ:** ${d.glossary_notes}`] : []),
      "", "## น้ำเสียงตัวละคร", "", "| ตัวละคร | เรียกตัวเอง | เรียกคนอื่น | น้ำเสียง | ตัวอย่าง |", "|---|---|---|---|---|",
      ...d.voices.map(v => row([v.character, v.self_pronoun, v.address_others, v.tone, v.sample_th])),
      "", "## น้ำเสียงผู้เล่า", `- มุมมอง: ${d.narration.pov}`, `- ระดับภาษา: ${d.narration.register}`,
      `- สไตล์มุก: ${d.narration.humor_style}`, `- จังหวะ: ${d.narration.rhythm}`, "",
      `## DNA ความสนุกของเรื่องนี้ (สกัดจากตอน 1–${p.earlyN})`, ""];
    for (const x of d.dna)
      L.push(`**${x.code} ${x.name}** — ${x.how_th}`, `  ตัวอย่าง: ${x.examples.map(e => `ตอน ${e.chapter}: ${e.what_th}`).join("; ")}`, "");
    L.push("## คลังฮุกท้ายตอน (หมุนเวียน ห้ามรหัสเดียวกันเกิน 2 ตอนติด)", "",
      "| รหัส | แบบ | ทำอย่างไร | ตัวอย่างจากต้นเรื่อง | ใช้เมื่อ |", "|---|---|---|---|---|",
      ...d.hooks.map(h => row([h.code, h.name, h.how_th, `ตอน ${h.example.chapter}: ${h.example.what_th}`, h.use_when])));
    if (d.running_gags.length)
      L.push("", "## มุกประจำเรื่อง (เรียกกลับมาใช้ในช่วงแผ่วได้)", ...d.running_gags.map(g => `- **${g.gag}** (เริ่มตอน ${g.first_chapter}): ${g.reuse_th}`));
    L.push("", "## แผนที่ช่วงแผ่วและใบสั่งแก้", "", "สถิติจากสคริปต์ (เทียบช่วงต้นเรื่อง, 1.0 = เท่าช่วงต้น):", "",
      "| ตอน | บทพูด | ปิดท้ายมีแรงดึง | โน้ตนักเขียน | ชื่อตอนซ้ำ |", "|---|---|---|---|---|",
      ...p.segments.map(s => row([`${s.from}–${s.to}`, `${s.dqVs}x`, `${s.punchVs}x`, s.notes, s.repeats.join(", ") || "-"])));
    for (const z of d.zones) {
      L.push("", `### ตอน ${z.range}`, `- **อาการ:** ${z.symptom}`, `- **สาเหตุ:** ${z.cause}`, "- **ใบสั่งแก้:**",
        ...z.prescription.map((s, i) => `  ${i + 1}. ${s}`),
        `- **ใช้ DNA:** ${z.use_dna.join(", ")} · **หมุนฮุก:** ${z.rotate_hooks.join(", ")}`, `- **ห้าม:** ${z.avoid}`);
    }
    L.push("", "## คำเสี่ยงและวิธีแก้", "", "| รายการ | ตอน | วิธีแก้ | คำ/ภาพที่ใช้แทน |", "|---|---|---|---|",
      ...d.risk_edits.map(r => row([r.item, r.chapters, r.action, r.replacement_th])),
      "", "## เก็บกวาดไฟล์", ...(d.cleanup.length ? d.cleanup.map(x => `- ${x}`) : ["- ไม่มี"]));
    if (p.noteChapters.length) L.push(`- ตอนที่มีโน้ตนักเขียน (${p.noteChapters.length} ตอน): ${p.noteChapters.join(", ")}`);
    L.push("", "## ตัด / รวมตอน", ...(d.cut_merge.length ? d.cut_merge.map(c => `- **${c.range}:** ${c.action} — ${c.reason}`) : ["- ไม่มี"]),
      ...(d.ramp && d.ramp.rows.length ? rampMd(d.ramp) : []),
      "", "## จุดติดเหรียญ", d.paywall_advice, "", "## ข้อจำกัด", d.limitations, "");
    return L.join("\n");
  }

  const api = { decode, parse, profile, endingType, stripTail, promptG, promptA, promptB, promptC, rampRange, packPrompts, packMarkdown, extractJsons, mergeImported, normG, normA, normB, normC, toMarkdown, FIXED_RULES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Core = api;
})(typeof self !== "undefined" ? self : this);
