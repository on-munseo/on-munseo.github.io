// T6 서식 채우기(MCP 도구) — node scripts/run_t6.mjs <도구>. 원본을 work/t6/<도구>/ 로 복사해 채우고 결과를 t6/out/<도구>/<id>.hwpx 로. 값은 {서식에 적힌 이름: 값}.
import { Client } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import fs from "fs"; import os from "os"; import path from "path";
import { S } from "./servers.mjs";
const tool = process.argv[2]; const TIMEOUT = 60000; const s = S[tool];
const W = path.resolve(`work/t6/${tool}`), O = path.resolve(`t6/out/${tool}`); fs.mkdirSync(W, { recursive: true }); fs.mkdirSync(O, { recursive: true });
const text = r => (r.content || []).filter(x => x.type === "text").map(x => x.text).join("\n");
async function start() {
  const t = new StdioClientTransport({ command: s.cmd.includes("/") ? path.resolve(s.cmd) : s.cmd, args: s.args.map(a => a.startsWith("tools/") ? path.resolve(a) : a), stderr: "ignore",
    env: { ...process.env, ...(s.env || {}), ...(tool === "airmang" ? { HWPX_AUTOMATION_WORKSPACE_ROOTS: JSON.stringify([W, O]) } : {}) } });
  const c = new Client({ name: "bench", version: "1" }); await c.connect(t); return c;
}
const call = async (c, n, a) => { const r = await c.callTool({ name: n, arguments: a }, undefined, { timeout: TIMEOUT }); if (r.isError) throw new Error(n + ": " + text(r).slice(0, 300)); return text(r); };
// (T5 에서 쓴 도움 함수 — 여기선 안 씀): 글자 사이에 굵게(**)·빈칸·태그가 끼어도 찾음(사람·AI 가 할 만한 만큼)
function looseFind(md, find) {
  const esc = [...find.replace(/\s+/g, "")].map(ch => ch.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const re = new RegExp(esc.join("(?:\\*\\*|\\s|<[^>]+>|\\\\)*"));
  const m = md.match(re); return m ? [m.index, m[0].length] : null;
}
async function edit(c, t, inp, out) {
  const vals = Object.fromEntries(t.fields.map(f => [f.label, f.value]));
  const paths = Object.fromEntries(t.fields.map(f => [`${f.label} > right`, f.value]));
  if (tool === "on") return call(c, "on_fill", { file_path: inp, values: vals, output_path: out });
  if (tool === "kordoc") return call(c, "fill_form", { file_path: inp, fields: vals, output_path: out });
  if (tool === "airmang") { const r = await call(c, "fill_by_path", { filename: inp, mappings: paths }); fs.copyFileSync(inp, out); return r; }
  if (tool === "dayoun" || tool === "flamingo") {
    const id = JSON.parse(await call(c, "open_document", { file_path: inp })).doc_id;
    const r = await call(c, "fill_by_path", { doc_id: id, mappings: paths });
    await call(c, "save_document", { doc_id: id, output_path: out }); await call(c, "close_document", { doc_id: id }).catch(() => {}); return r;
  }
}
const raw = `raw/t6_${tool}.jsonl`; fs.writeFileSync(raw, "");
const tasks = fs.readFileSync("lists/t6_tasks.jsonl", "utf8").trim().split("\n").map(l => JSON.parse(l));
let c = await start();
// 데우기: 첫 과제를 한 번
try { fs.copyFileSync(tasks[0].file, `${W}/_warm.hwpx`); await edit(c, tasks[0], `${W}/_warm.hwpx`, `${O}/_warm.hwpx`); } catch {}
for (const f of [...fs.readdirSync(W).map(x => `${W}/${x}`), ...fs.readdirSync(O).map(x => `${O}/${x}`)]) if (path.basename(f).startsWith("_warm")) fs.rmSync(f);
for (const t of tasks) {
  const inp = `${W}/${t.id}.hwpx`, out = `${O}/${t.id}.hwpx`; fs.copyFileSync(t.file, inp); if (fs.existsSync(out)) fs.rmSync(out);
  const t0 = performance.now(); let rec;
  try {
    const r = await Promise.race([edit(c, t, inp, out), new Promise((_, j) => setTimeout(() => j(new Error("TIMEOUT")), TIMEOUT + 1000))]);
    if (!fs.existsSync(out)) { const m = String(r).match(/(\/[^"\s]+?\.hwpx)/g); const f = m && m.find(x => fs.existsSync(x) && x !== inp); if (f) fs.copyFileSync(f, out); }
    rec = { id: t.id, ok: fs.existsSync(out), ms: Math.round(performance.now() - t0), msg: String(r).slice(0, 300) };
  } catch (e) {
    rec = { id: t.id, ok: false, timeout: /TIMEOUT/.test(e.message), ms: Math.round(performance.now() - t0), err: String(e.message).slice(0, 400) };
    if (rec.timeout) { try { await c.close(); } catch {} c = await start(); }
  }
  rec.load = os.loadavg()[0].toFixed(2); fs.appendFileSync(raw, JSON.stringify(rec) + "\n");
}
await c.close().catch(() => {}); console.log("t6", tool, "끝"); process.exit(0);
