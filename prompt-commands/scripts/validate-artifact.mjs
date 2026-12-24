import { existsSync, readdirSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const fail = (m) => { console.error("FAIL:", m); process.exit(1); };
for (const f of ["dist/server/index.js", "dist/.openai/hosting.json"]) {
  if (!existsSync(f)) fail("missing " + f);
}
const mod = await import(pathToFileURL(resolve("dist/server/index.js")).href);
if (typeof mod.default?.fetch !== "function") fail("default export needs fetch()");
const res = await mod.default.fetch(new Request("http://x/"), {}, {});
if (res.status !== 200) fail("GET / returned " + res.status);
const html = await res.text();
if (!html.includes("<!doctype html>")) fail("not html");
const nf = await mod.default.fetch(new Request("http://x/nope"), {}, {});
if (nf.status !== 404) fail("unknown path should be 404");
console.log("OK: dist valid,", html.length, "bytes");
