// 읽기 측정 — node scripts/run_read.mjs <과제(t1|t2)> <도구> <목록.jsonl> [--speed]
// 도구(MCP 서버)를 한 번 띄워 데우기 1번 뒤 문서를 하나씩 부른다. 문서마다 60초 넘으면 「시간 넘김」, 서버를 다시 띄운다.
// 결과: raw/<과제>_<도구>.jsonl (문서마다 한 줄), out/<과제>/<도구>/<id>.txt (도구가 돌려준 글 그대로)
import { Client } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import fs from "fs"; import os from "os";
import { S } from "./servers.mjs";
const [task, tool, list] = process.argv.slice(2);
const speed = process.argv.includes("--speed");
const TIMEOUT = 60000;
// 도구마다 「문서 전체 읽기」 대표 기능(도구 설명서에 적힌 것)
const ADAPT = {
  treesoop: { server: "treesoop", calls: f => [["read_hwp", { file_path: f }]] },
  treesoop_md: { server: "treesoop", calls: f => [["convert_hwp_markdown", { file_path: f }]] },
  airmang: { server: "airmang", calls: f => [["document_to_markdown", { filename: f }]] },
  airmang_ingest: { server: "airmang_ingest", calls: f => [["document_to_markdown", { filename: f }]] },
  airmang_text: { server: "airmang", calls: f => [["get_document_text", { filename: f }]] },
  dayoun: { server: "dayoun", open: true },
  flamingo: { server: "flamingo", open: true },
  // T3 보조: 표 전용 기능
  dayoun_tables: { server: "dayoun", tableflow: true },
  flamingo_tables: { server: "flamingo", tableflow: true },
  on_tables: { server: "on", calls: f => [["on_tables", { file_path: f }]] },
  on_tables_all: { server: "on", calls: f => [["on_tables", { file_path: f, all: true }]] },
  treesoop_tables: { server: "treesoop", calls: f => [["read_hwp_tables", { file_path: f }]] },
  kordoc: { server: "kordoc", calls: f => [["parse_document", { file_path: f }]] },
  on: { server: "on", calls: f => [["on_read", { file_path: f }]] },
  jkf87hwp: { server: "jkf87hwp", calls: f => [["hwp_read_file", { path: f }]] },
};
const A = ADAPT[tool]; const s = S[A.server];
function textOf(r) {
  const parts = [];
  for (const x of r.content || []) if (x.type === "text") parts.push(x.text);
  return parts.join("\n");
}
async function start() {
  const t = new StdioClientTransport({ command: s.cmd, args: s.args, stderr: "ignore", env: { ...process.env, ...(s.env || {}) }, cwd: s.cwd });
  const c = new Client({ name: "bench", version: "1" });
  await c.connect(t, { timeout: TIMEOUT });
  return c;
}
async function readOne(c, f) {
  if (A.tableflow) { // 열기 → get_tables → 표마다 get_table → 닫기. 결과는 {bench_tables:[{rows,cols,cells}]} 로 묶음
    const o = await c.callTool({ name: "open_document", arguments: { file_path: f } }, undefined, { timeout: TIMEOUT });
    if (o.isError) return { isError: true, text: textOf(o) };
    const id = JSON.parse(textOf(o)).doc_id;
    const L = JSON.parse(textOf(await c.callTool({ name: "get_tables", arguments: { doc_id: id } }, undefined, { timeout: TIMEOUT }))).tables || [];
    const out = [];
    for (const t of L) {
      const r = await c.callTool({ name: "get_table", arguments: { doc_id: id, section_index: t.section, table_index: t.index } }, undefined, { timeout: TIMEOUT });
      try { const d = JSON.parse(textOf(r)); out.push({ rows: d.rows, cols: d.cols, cells: (d.data || []).map(row => row.map(x => (x && x.text) || "")) }); }
      catch { out.push({ rows: t.rows, cols: t.cols, cells: [], err: textOf(r).slice(0, 100) }); }
    }
    await c.callTool({ name: "close_document", arguments: { doc_id: id } }, undefined, { timeout: TIMEOUT }).catch(() => {});
    return { isError: false, text: JSON.stringify({ bench_tables: out }) };
  }
  if (A.open) { // 열기 → 글 → 닫기
    const o = await c.callTool({ name: "open_document", arguments: { file_path: f } }, undefined, { timeout: TIMEOUT });
    if (o.isError) return { isError: true, text: textOf(o) };
    const id = JSON.parse(textOf(o)).doc_id;
    const r = await c.callTool({ name: A.second || "get_document_text", arguments: { doc_id: id } }, undefined, { timeout: TIMEOUT });
    await c.callTool({ name: "close_document", arguments: { doc_id: id } }, undefined, { timeout: TIMEOUT }).catch(() => {});
    return { isError: !!r.isError, text: textOf(r) };
  }
  let out = [], err = false;
  for (const [n, a] of A.calls(f)) { const r = await c.callTool({ name: n, arguments: a }, undefined, { timeout: TIMEOUT }); out.push(textOf(r)); err ||= !!r.isError; }
  return { isError: err, text: out.join("\n") };
}
const docs = fs.readFileSync(list, "utf8").trim().split("\n").map(l => JSON.parse(l));
const odir = `out/${task}/${tool}`; fs.mkdirSync(odir, { recursive: true });
const rawf = `raw/${task}_${tool}${speed ? "_speed" : ""}.jsonl`;
const done = new Set(fs.existsSync(rawf) ? fs.readFileSync(rawf, "utf8").trim().split("\n").filter(Boolean).map(l => JSON.parse(l).id) : []);
let c = await start();
// 데우기 1번(목록 첫 문서, 기록하지 않음)
try { await readOne(c, docs[0].file); } catch (e) { try { await c.close(); } catch {} c = await start(); }
for (const d of docs) {
  if (done.has(d.id)) continue;
  const t0 = performance.now(); let rec;
  // 61초에 끊는 안전장치(도구가 응답하지 않을 때)
  let timer; const guard = new Promise((_, rej) => { timer = setTimeout(() => rej(new Error("TIMEOUT")), TIMEOUT + 1000); });
  try {
    const r = await Promise.race([readOne(c, d.file), guard]);
    const ms = performance.now() - t0;
    fs.writeFileSync(`${odir}/${d.id}.txt`, r.text);
    rec = { id: d.id, ok: !r.isError, isError: r.isError, ms: Math.round(ms), len: r.text.length, err: r.isError ? r.text.slice(0, 300) : undefined };
  } catch (e) {
    const ms = performance.now() - t0; const to = /timed out|TIMEOUT|-32001/i.test(String(e.message || e));
    rec = { id: d.id, ok: false, timeout: to, ms: Math.round(ms), err: String(e.message || e).slice(0, 300) };
    if (to || /closed|EPIPE|not connected/i.test(String(e.message))) { try { await c.close(); } catch {} c = await start(); }
  } finally { clearTimeout(timer); }
  rec.load = os.loadavg()[0].toFixed(2);
  fs.appendFileSync(rawf, JSON.stringify(rec) + "\n");
}
await c.close().catch(() => {});
console.log(`${task} ${tool} 끝 ${docs.length}`);
process.exit(0);
