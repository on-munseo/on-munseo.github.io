// T5 고치기(MCP 도구) — node scripts/run_t5.mjs <도구>. 원본을 work/t5/<도구>/ 로 복사해 고치고 결과를 t5/out/<도구>/<id>.hwpx 로.
import { Client } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import fs from "fs"; import os from "os"; import path from "path";
import { S } from "./servers.mjs";
const tool = process.argv[2]; const TIMEOUT = 60000; const s = S[tool];
const W = path.resolve(`work/t5/${tool}`), O = path.resolve(`t5/out/${tool}`); fs.mkdirSync(W, { recursive: true }); fs.mkdirSync(O, { recursive: true });
const text = r => (r.content || []).filter(x => x.type === "text").map(x => x.text).join("\n");
async function start() {
  const t = new StdioClientTransport({ command: s.cmd.includes("/") ? path.resolve(s.cmd) : s.cmd, args: s.args.map(a => a.startsWith("tools/") ? path.resolve(a) : a), stderr: "ignore",
    env: { ...process.env, ...(s.env || {}), ...(tool === "airmang" ? { HWPX_AUTOMATION_WORKSPACE_ROOTS: JSON.stringify([W, O]) } : {}) } });
  const c = new Client({ name: "bench", version: "1" }); await c.connect(t); return c;
}
const call = async (c, n, a) => { const r = await c.callTool({ name: n, arguments: a }, undefined, { timeout: TIMEOUT }); if (r.isError) throw new Error(n + ": " + text(r).slice(0, 300)); return text(r); };
// 마크다운 안에서 문장 찾기: 글자 사이에 굵게(**)·빈칸·태그가 끼어도 찾음(사람·AI 가 할 만한 만큼)
function looseFind(md, find) {
  const esc = [...find.replace(/\s+/g, "")].map(ch => ch.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const re = new RegExp(esc.join("(?:\\*\\*|\\s|<[^>]+>|\\\\)*"));
  const m = md.match(re); return m ? [m.index, m[0].length] : null;
}
async function edit(c, t, inp, out) {
  if (tool === "on") return call(c, "on_edit", { file_path: inp, replace: [{ find: t.find, to: t.to }], output_path: out });
  if (tool === "treesoop") return call(c, "replace_hwp_text", { file_path: inp, old_text: t.find, new_text: t.to, output_path: out });
  if (tool === "airmang") { const r = await call(c, "search_and_replace", { filename: inp, find_text: t.find, replace_text: t.to }); fs.copyFileSync(inp, out); return r; }
  if (tool === "dayoun" || tool === "flamingo") {
    const id = JSON.parse(await call(c, "open_document", { file_path: inp })).doc_id;
    const r = await call(c, "replace_text", { doc_id: id, old_text: t.find, new_text: t.to });
    await call(c, "save_document", { doc_id: id, output_path: out }); await call(c, "close_document", { doc_id: id }).catch(() => {}); return r;
  }
  if (tool === "kordoc") {
    const md = await call(c, "parse_document", { file_path: inp, keep_layout_tables: true });
    let e;
    if (md.includes(t.find)) e = md.replace(t.find, t.to);
    else { const m = looseFind(md, t.find); if (!m) throw new Error("마크다운에서 문장을 못 찾음"); e = md.slice(0, m[0]) + t.to + md.slice(m[0] + m[1]); }
    return call(c, "patch_document", { file_path: inp, edited_markdown: e, output_path: out });
  }
}
const raw = `raw/t5_${tool}.jsonl`; fs.writeFileSync(raw, "");
const tasks = fs.readFileSync("lists/t5_tasks.jsonl", "utf8").trim().split("\n").map(l => JSON.parse(l));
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
await c.close().catch(() => {}); console.log("t5", tool, "끝"); process.exit(0);
