// Prompt command library — single-file Worker (ES module). No assets, no deps.
const RULES = [
  "ตอบเป็นภาษาไทย",
  "แยก ยืนยันแล้ว / อนุมาน / ไม่ทราบ และไม่แต่งข้อมูล",
  "ถ้าข้อมูลไม่พอ ให้ถามไม่เกิน 3 ข้อ หรือระบุสมมติฐานที่ใช้",
  "จบด้วยสรุป 1–2 บรรทัดและขั้นตอนถัดไป",
];

const CATS = ["วิเคราะห์ปัญหา", "ตัดสินใจและวางแผน", "ตรวจและท้าทาย", "พัฒนางาน", "ตลาดและการสื่อสาร", "ตัวปรับ"];

// [name, category index, title, instruction, isNew]
const CMDS = [
  ["ROOT", 0, "หาต้นตอจริง", "หาต้นตอของปัญหาจริง ๆ อย่าแก้เฉพาะอาการ แยก ข้อสังเกต / สาเหตุที่เป็นไปได้ / หลักฐานสนับสนุนและขัดแย้ง / การตรวจที่ถูกที่สุดเพื่อแยกสาเหตุ ก่อนเสนอวิธีแก้ที่ต้นเหตุ ถ้าหลักฐานยังไม่พอ ให้บอกว่ายังสรุปไม่ได้"],
  ["DEBUG", 0, "หา bug จากอาการจริง", "Debug จากอาการจริง: ระบุ expected vs actual, จุด reproduce, error ที่มี, สมมติฐานหลักและคู่แข่ง แล้วตรวจจุดที่แยกสาเหตุได้ก่อนแก้โค้ด"],
  ["WEBFIX", 0, "ซ่อมเว็บไม่กระทบส่วนอื่น", "ซ่อมเว็บด้วย inspect → reproduce → smallest patch → ยืนยันว่าอาการเดิมหาย → regression check ห้าม rewrite ทั้งระบบถ้าปัญหาอยู่เฉพาะจุด"],
  ["DIG", 0, "ขุดให้ลึก", "ขุดวิเคราะห์ให้ลึกกว่าระดับผิว แยกสาเหตุ กลไก ข้อจำกัด จุดเสี่ยง และรายละเอียดที่มีผลต่อผลลัพธ์จริง"],
  ["BREAKDOWN", 0, "ย่อยปัญหาเป็นส่วนเล็ก", "แบ่งปัญหาเป็นส่วนย่อยที่เป็นอิสระที่สุด ระบุผลลัพธ์ที่คาดหวังและวิธีตรวจแต่ละส่วน แล้วเรียงตามสิ่งที่ต้องแก้ก่อน"],

  ["SOLUTIONS", 1, "เสนอหลายวิธีแก้", "เสนอ 3–5 วิธีที่ต่างกันจริง บอกหลักการ ข้อดี ข้อเสีย ค่าใช้จ่าย/ทรัพยากรถ้าทราบ และเงื่อนไขสำเร็จ โดยไม่แต่งข้อมูล ปิดด้วยวิธีที่แนะนำ 1 ข้อพร้อมเหตุผล"],
  ["COMPARE", 1, "เปรียบเทียบตัวเลือก", "เทียบตัวเลือกเป็นตารางตามเกณฑ์ที่ให้ ถ้าไม่ได้ให้เกณฑ์ ให้เสนอเกณฑ์ก่อน", true],
  ["DECIDE", 1, "ช่วยตัดสินใจ", "ให้น้ำหนักเกณฑ์ ให้คะแนนแต่ละตัวเลือก แล้วสรุปคำแนะนำ พร้อมบอกว่าอะไรจะทำให้ต้องเปลี่ยนใจ", true],
  ["PLAN", 1, "วางแผนทีละขั้น", "แปลงเป้าหมายเป็นขั้นตอน ผู้รับผิดชอบ ลำดับ ความเสี่ยง และจุดตรวจ", true],
  ["PREMORTEM", 1, "สมมติว่าแผนล้ม", "สมมติว่าแผนนี้ล้มเหลวแล้ว หาสาเหตุ 5 อันดับแรก แล้วเสนอวิธีป้องกันแต่ละข้อ", true],
  ["GOALS", 1, "แปลงไอเดียเป็นเป้าหมาย", "แปลงความต้องการเป็นเป้าหมายที่ตรวจสอบได้ กำหนดตัวชี้วัด กรอบเวลา เงื่อนไขสำเร็จ และระบุสิ่งที่ยังไม่มีข้อมูล"],

  ["VERIFY", 2, "ตรวจข้อเท็จจริง", "ตรวจข้อเท็จจริงและข้อมูลก่อนสรุป แยกเป็น ยืนยันแล้ว / อนุมาน / ยังไม่ทราบ และอย่าเปลี่ยนสิ่งที่ไม่มีหลักฐานให้กลายเป็นข้อเท็จจริง"],
  ["COUNTER", 2, "หาข้อโต้แย้งที่แรงที่สุด", "ท้าทายข้อสรุปปัจจุบัน หา counterargument ที่แข็งแรงที่สุด จุดที่อาจผิด และหลักฐานแบบใดที่จะทำให้ต้องเปลี่ยนข้อสรุป"],
  ["GAPS", 2, "หาจุดโหว่", "ตรวจหาสิ่งที่ตกหล่น ทั้งข้อมูล เงื่อนไข edge case ความต่อเนื่อง และเกณฑ์สำเร็จ แล้วเรียงจากที่กระทบผลลัพธ์มากที่สุด"],
  ["FINALCHECK", 2, "ตรวจรอบสุดท้าย", "ตรวจกับโจทย์เดิมและเกณฑ์สำเร็จ ตอบเป็นเช็กลิสต์ ผ่าน/ไม่ผ่าน: ความครบ ความถูกต้อง ความสอดคล้อง รูปแบบ และข้อผิดพลาดสำคัญ ก่อนประกาศว่างานเสร็จ"],
  ["TEST", 2, "สร้าง test cases", "เขียน test cases ที่ทดสอบพฤติกรรมจริงของปัญหานี้ ครอบคลุมเคสที่เคยพัง edge cases และ regression สำคัญ โดยไม่เขียน test ที่แค่ทำซ้ำ implementation"],

  ["IMPROVE", 3, "อัปเกรดให้ดีกว่าเดิม", "ประเมินงานปัจจุบันกับเป้าหมายจริง หา 3 จุดที่จำกัดคุณภาพมากที่สุด แล้วอัปเกรดเฉพาะจุดที่ให้ผลสูง รักษาสิ่งที่ดีอยู่แล้ว ถ้าไม่ระบุเป้าหมาย ให้ถามหรือบอกสมมติฐาน"],
  ["REWRITE", 3, "เขียนใหม่", "เขียนใหม่ตามโทนหรือกลุ่มผู้อ่านที่กำหนด คงความหมายเดิม และบอกว่าเปลี่ยนอะไรบ้าง", true],
  ["MOBILE", 3, "ตรวจเว็บบนมือถือ", "ตรวจ UX มือถือก่อน desktop: viewport, touch target (ขั้นต่ำ ~44px), sticky/fixed, safe area, keyboard overlay, horizontal overflow, ความอ่านง่าย, เน็ตช้า และ flow ที่จบภายในไม่กี่แตะ"],

  ["PERSONA", 4, "จำลองกลุ่มเป้าหมาย", "สังเคราะห์ persona จากข้อมูลที่ให้ ระบุเป้าหมาย ความกังวล ข้อจำกัด และพฤติกรรม หากไม่มีข้อมูลจริงให้ติดป้ายว่า “สมมติฐาน”"],
  ["MARKET", 4, "วิเคราะห์ตลาด", "วิเคราะห์กลุ่มผู้อ่านหรือลูกค้า คู่แข่ง รูปแบบความต้องการ และช่องว่าง แยกข้อมูลที่ตรวจได้ (ระบุแหล่งและวันที่) ออกจากข้อสันนิษฐาน"],
  ["COPYWRITER", 4, "เขียนคำโฆษณา", "เขียนข้อความโฆษณา 3 เวอร์ชันสำหรับกลุ่มเป้าหมายที่กำหนด มี hook ประโยชน์ที่ตรวจได้ และ CTA ระบุช่องทาง ความยาว และโทน ห้ามแต่งรีวิวหรือผลลัพธ์"],
  ["SUMMARY", 4, "สรุปให้กระชับ", "สรุปเป็นประเด็นหลัก 3–5 ข้อ ตามด้วยสิ่งที่ต้องตัดสินใจหรือทำต่อ", true],
  ["EXPLAIN", 4, "อธิบายให้เข้าใจง่าย", "อธิบายให้คนไม่มีพื้นฐานเข้าใจ เริ่มจากภาพรวมและตัวอย่าง แล้วค่อยลงรายละเอียด", true],

  ["SCOPE", 5, "ล็อกขอบเขต", "ล็อกขอบเขตตามคำขอนี้อย่างเคร่งครัด ระบุสิ่งที่รวม สิ่งที่ไม่รวม และห้ามลด/ขยาย/เปลี่ยนโจทย์เองโดยไม่บอก"],
  ["TIGHT", 5, "ตอบสั้นตรงประเด็น", "ตอบกระชับ ไม่เกิน ~10 บรรทัด ตัดคำเกริ่น แต่คงเงื่อนไข ข้อยกเว้น และข้อควรระวังสำคัญ"],
  ["ALLIN", 5, "ทุ่มสุดตัว", "ทำเต็มที่ภายในขอบเขต ใช้การวิเคราะห์ ตรวจข้อเท็จจริง edge cases และ final check ให้ครบ เน้นผลลัพธ์ที่พร้อมใช้ ไม่ใช่แค่คำตอบยาว ถ้าใช้คู่กับ /TIGHT ให้ตัดรายละเอียดออกแต่ยังต้องตรวจครบ"],
  ["ASK", 5, "ถามก่อนทำ", "ก่อนเริ่ม ให้ถามคำถามที่สำคัญที่สุดไม่เกิน 3 ข้อ แล้วรอคำตอบก่อนลงมือ", true],
];

const DATA = {
  rules: RULES,
  cats: CATS,
  cmds: CMDS.map(([name, cat, title, text, isNew]) => ({ name, cat, title, text, isNew: !!isNew })),
};

// Runs in the browser. Serialized with toString(), so it must be self-contained.
function client(D) {
  var $ = function (id) { return document.getElementById(id); };
  var state = { q: "", cat: -1, rules: false };
  var list = $("list"), toast = $("toast"), timer;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function payload(c) {
    var s = "/" + c.name + " — " + c.title + "\n" + c.text;
    if (state.rules) s = "กติกากลาง:\n- " + D.rules.join("\n- ") + "\n\n" + s;
    return s;
  }
  function say(msg) {
    toast.textContent = msg; toast.classList.add("on");
    clearTimeout(timer); timer = setTimeout(function () { toast.classList.remove("on"); }, 1600);
  }
  function copy(text) {
    var done = function () { say("คัดลอกแล้ว"); };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else fallback();
    function fallback() {
      var t = el("textarea"); t.value = text; t.style.cssText = "position:fixed;opacity:0";
      document.body.appendChild(t); t.select();
      try { document.execCommand("copy"); done(); } catch (e) { say("คัดลอกไม่ได้ ลองกดค้างที่ข้อความ"); }
      t.remove();
    }
  }
  function render() {
    var q = state.q.trim().toLowerCase(), shown = 0;
    list.textContent = "";
    D.cats.forEach(function (cn, ci) {
      if (state.cat !== -1 && state.cat !== ci) return;
      var items = D.cmds.filter(function (c) {
        return c.cat === ci && (!q || (c.name + " " + c.title + " " + c.text).toLowerCase().indexOf(q) !== -1);
      });
      if (!items.length) return;
      var sec = el("section"); sec.appendChild(el("h2", "", cn));
      items.forEach(function (c) {
        shown++;
        var card = el("article", "card");
        var head = el("div", "head");
        head.appendChild(el("code", "name", "/" + c.name));
        if (c.isNew) head.appendChild(el("span", "new", "ใหม่"));
        card.appendChild(head);
        card.appendChild(el("h3", "", c.title));
        card.appendChild(el("p", "", c.text));
        var b = el("button", "copy", "คัดลอกคำสั่ง");
        b.type = "button";
        b.addEventListener("click", function () { copy(payload(c)); });
        card.appendChild(b);
        sec.appendChild(card);
      });
      list.appendChild(sec);
    });
    if (!shown) list.appendChild(el("p", "empty", "ไม่พบคำสั่งที่ตรงกับ “" + state.q + "”"));
    $("count").textContent = shown + " / " + D.cmds.length + " คำสั่ง";
  }

  var chips = $("chips");
  ["ทั้งหมด"].concat(D.cats).forEach(function (name, i) {
    var b = el("button", "chip" + (i === 0 ? " on" : ""), name);
    b.type = "button";
    b.addEventListener("click", function () {
      state.cat = i - 1;
      Array.prototype.forEach.call(chips.children, function (x, j) { x.classList.toggle("on", j === i); });
      render();
    });
    chips.appendChild(b);
  });
  $("q").addEventListener("input", function (e) { state.q = e.target.value; render(); });
  $("rules").addEventListener("change", function (e) { state.rules = e.target.checked; });
  $("rulesList").textContent = D.rules.map(function (r) { return "• " + r; }).join("\n");
  render();
}

const CSS = `
:root{color-scheme:light dark;--bg:#f6f7f9;--fg:#1b1f24;--mut:#5b6672;--card:#fff;--bd:#dde2e8;--ac:#2f6fed;--acfg:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#12151a;--fg:#e8ecf1;--mut:#9aa6b2;--card:#1a1f26;--bd:#2b323b;--ac:#6b9bff;--acfg:#0b1220}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,"Noto Sans Thai","Sarabun",sans-serif;
 padding:0 max(16px,env(safe-area-inset-right)) env(safe-area-inset-bottom) max(16px,env(safe-area-inset-left))}
main{max-width:860px;margin:0 auto;padding-bottom:64px}
header{padding:24px 0 8px}
h1{margin:0 0 4px;font-size:1.5rem}
.sub{margin:0;color:var(--mut);font-size:.95rem}
.bar{position:sticky;top:0;z-index:2;background:var(--bg);padding:12px 0 8px;border-bottom:1px solid var(--bd)}
#q{width:100%;min-height:44px;padding:10px 14px;border:1px solid var(--bd);border-radius:10px;background:var(--card);color:var(--fg);font:inherit}
#chips{display:flex;gap:8px;overflow-x:auto;padding:10px 0 2px;scrollbar-width:none}
#chips::-webkit-scrollbar{display:none}
.chip{flex:none;min-height:40px;padding:6px 14px;border:1px solid var(--bd);border-radius:999px;background:var(--card);color:var(--fg);font:inherit;font-size:.9rem}
.chip.on{background:var(--ac);color:var(--acfg);border-color:var(--ac)}
.opts{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:12px 0 0;font-size:.9rem;color:var(--mut)}
.opts label{display:flex;gap:8px;align-items:center;min-height:44px;cursor:pointer}
.opts input{width:20px;height:20px}
details{margin:0 0 8px;color:var(--mut);font-size:.9rem}
summary{cursor:pointer;min-height:32px}
#rulesList{white-space:pre-wrap;margin:4px 0 0}
h2{font-size:1.05rem;margin:24px 0 8px;color:var(--mut)}
.card{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:14px 16px;margin:0 0 10px}
.head{display:flex;gap:8px;align-items:center}
.name{font:600 .95rem ui-monospace,monospace;color:var(--ac)}
.new{font-size:.72rem;padding:1px 8px;border-radius:999px;background:var(--ac);color:var(--acfg)}
.card h3{margin:2px 0 4px;font-size:1rem}
.card p{margin:0 0 10px;color:var(--mut);font-size:.92rem;overflow-wrap:anywhere}
.copy{min-height:44px;padding:8px 16px;border:0;border-radius:10px;background:var(--ac);color:var(--acfg);font:inherit;font-weight:600;width:100%}
@media(min-width:560px){.copy{width:auto}}
.empty{text-align:center;color:var(--mut);padding:32px 0}
#toast{position:fixed;left:50%;bottom:calc(24px + env(safe-area-inset-bottom));transform:translate(-50%,20px);opacity:0;pointer-events:none;
 background:var(--fg);color:var(--bg);padding:10px 18px;border-radius:999px;transition:.2s}
#toast.on{opacity:1;transform:translate(-50%,0)}
`;

function page() {
  return `<!doctype html>
<html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>คลังคำสั่ง Prompt</title>
<style>${CSS}</style></head>
<body><main>
<header><h1>คลังคำสั่ง Prompt</h1><p class="sub">กดคัดลอกแล้ววางในแชตได้เลย ใช้ตัวปรับควบกับคำสั่งอื่นได้ เช่น /DEBUG /TIGHT</p></header>
<div class="bar"><input id="q" type="search" placeholder="ค้นหาคำสั่ง เช่น debug, ตลาด, สรุป" aria-label="ค้นหาคำสั่ง" autocomplete="off">
<div id="chips" role="group" aria-label="หมวด"></div>
<div class="opts"><label><input id="rules" type="checkbox"> แนบกติกากลางตอนคัดลอก</label><span id="count" aria-live="polite"></span></div></div>
<details><summary>ดูกติกากลาง</summary><div id="rulesList"></div></details>
<div id="list"></div>
</main><div id="toast" role="status"></div>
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
