// ตรวจว่า core.js ให้ผลเท่ากับ enhance.py: node qc_tool/artifact/test_core.js <ไฟล์.txt> [ไฟล์ผลจาก python.json]
const fs = require("fs");
const C = require("./core.js");
const f = process.argv[2];
const nv = C.parse(C.decode(fs.readFileSync(f)), f);
const p = C.profile(nv);
const out = { title: nv.title, author: nv.author, n: p.chapters, early: p.earlyN,
  segs: p.segments.map(s => [s.from, s.to, s.score, s.dqVs, s.punchVs]), flat: p.flat.map(s => s.from),
  names: p.names.slice(0, 8), risks: p.risks.slice(0, 5),
  lenA: C.promptA(nv, p, "My Novel", null).length };
const a = C.normA({ dna: [{ code: "D1", name: "x", how_th: "y", examples: [] }], hooks: [], running_gags: [] });
out.lenB = C.promptB(nv, p, "My Novel", null, a).length;
out.bytesB = Buffer.byteLength(C.promptB(nv, p, "My Novel", null, a));
const md = C.toMarkdown(nv, p, Object.assign(a, C.normB({})), "My Novel");
out.mdOk = md.includes("กฎเหล็ก") && md.includes("แผนที่ช่วงแผ่ว");
console.log(JSON.stringify(out));
if (process.argv[3]) {
  const py = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
  const same = JSON.stringify(py.segs) === JSON.stringify(out.segs) && JSON.stringify(py.flat) === JSON.stringify(out.flat)
    && JSON.stringify(py.names) === JSON.stringify(out.names) && JSON.stringify(py.risks) === JSON.stringify(out.risks) && py.n === out.n;
  console.log(same ? "PARITY OK" : "PARITY MISMATCH");
  process.exit(same ? 0 : 1);
}
