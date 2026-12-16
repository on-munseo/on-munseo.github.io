// T4 만들기(MCP 도구) — node scripts/run_t4.mjs <도구>
// 원고 t4/manuscripts/mXX.md 10개 → t4/out/<도구>/mXX.hwpx. 기록 raw/t4_make_<도구>.jsonl
// 마크다운을 바로 받는 도구는 원고 그대로, 아닌 도구(treesoop·dayoun·flamingo)는 t4/blocks 덩이를 그 도구의 만들기 기능으로 옮김(어댑터).
import { Client } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import fs from "fs"; import os from "os"; import path from "path";
import { S } from "./servers.mjs";
const tool = process.argv[2]; const TIMEOUT = 60000;
const server = { on_gov: "on", flamingo_build: "flamingo", dayoun_style: "dayoun", treesoop_style: "treesoop" }[tool] || tool;
const s = S[server];
const W = path.resolve("t4/out/" + tool); fs.mkdirSync(W, { recursive: true });
const text = r => (r.content || []).filter(x => x.type === "text").map(x => x.text).join("\n");
async function start() {
  const t = new StdioClientTransport({ command: s.cmd.includes("/") ? path.resolve(s.cmd) : s.cmd, args: s.args.map(a => a.startsWith("tools/") ? path.resolve(a) : a), stderr: "ignore", env: { ...process.env, ...(s.env || {}), ...(tool === "airmang" ? { HWPX_AUTOMATION_WORKSPACE_ROOTS: JSON.stringify([W]) } : {}) }, cwd: tool === "airmang" ? W : undefined });
  const c = new Client({ name: "bench", version: "1" }); await c.connect(t); return c;
}
const call = async (c, n, a) => { const r = await c.callTool({ name: n, arguments: a }, undefined, { timeout: TIMEOUT }); if (r.isError) throw new Error(n + ": " + text(r).slice(0, 300)); return text(r); };
async function make(c, md, blocks, out) {
  if (tool === "kordoc") return call(c, "generate_document", { markdown: md, output_path: out });
  if (tool === "on") return call(c, "on_write", { markdown: md, output_path: out });
  if (tool === "on_gov") return call(c, "on_write_gov", { style: "보고서", markdown: md, output_path: out });
  if (tool === "airmang") {
    const p = JSON.parse(await call(c, "markdown_to_document_plan", { markdown: md }));
    const plan = p.document_plan || p.plan || p;
    return call(c, "create_document_from_plan", { filename: out, document_plan: plan });
  }
  if (tool === "treesoop_style") { // 만든 뒤 제목마다 apply_hwp_text_style(굵게·# 16pt / ## 13pt)
    const items = blocks.map(b => b.type === "table" ? { type: "table", headers: b.headers, rows: b.rows } : { type: "text", text: b.text });
    await call(c, "create_hwpx_document", { output_path: out, content: JSON.stringify(items) });
    for (const b of blocks) if (b.type === "heading") await call(c, "apply_hwp_text_style", { file_path: out, target_text: b.text, bold: true, font_size: b.level === 1 ? 16 : 13, output_path: out });
    return "ok";
  }
  if (tool === "dayoun_style") { // dayoun 어댑터 + 제목 문단에 set_text_style(굵게·크게)
    const id = JSON.parse(await call(c, "create_document", { title: blocks[0].text, file_path: out })).doc_id;
    let idx = 0, ti = 0;
    for (const b of blocks) {
      if (b.type === "table") {
        const rows = [b.headers, ...b.rows];
        await call(c, "insert_table", { doc_id: id, section_index: 0, after_index: idx, rows: rows.length, cols: b.headers.length }); idx++;
        for (let r = 0; r < rows.length; r++) for (let k = 0; k < rows[r].length; k++)
          await call(c, "update_table_cell", { doc_id: id, section_index: 0, table_index: ti, row: r, col: k, text: rows[r][k] });
        ti++;
      } else {
        await call(c, "insert_paragraph", { doc_id: id, section_index: 0, after_index: idx, text: b.text }); idx++;
        // 제목 꾸밈은 다 넣은 뒤 get_paragraphs 로 자리를 찾아서
      }
    }
    const P = JSON.parse(await call(c, "get_paragraphs", { doc_id: id })).paragraphs;
    for (const b of blocks) if (b.type === "heading") {
      const p = P.find(x => x.text === b.text);
      if (p) await call(c, "set_text_style", { doc_id: id, section_index: p.section ?? 0, paragraph_index: p.index, bold: true, font_size: b.level === 1 ? 16 : 13 });
    }
    return call(c, "save_document", { doc_id: id, output_path: out });
  }
  if (tool === "treesoop") {
    const items = blocks.map(b => b.type === "table" ? { type: "table", headers: b.headers, rows: b.rows } : { type: "text", text: b.text });
    return call(c, "create_hwpx_document", { output_path: out, content: JSON.stringify(items) });
  }
  if (tool === "flamingo_build") { // flamingo 의 한 번에 만들기(build_document) — 제목은 굵게·크게(# 16pt, ## 13pt), 표는 data
    const id = JSON.parse(await call(c, "create_document", { title: blocks[0].text, file_path: out })).doc_id;
    const elements = blocks.map(b => b.type === "table" ? { type: "table", rows: b.rows.length + 1, cols: b.headers.length, data: [b.headers, ...b.rows] }
      : b.type === "heading" ? { type: "paragraph", text: b.text, bold: true, font_size: b.level === 1 ? 16 : 13 } : { type: "paragraph", text: b.text });
    await call(c, "build_document", { doc_id: id, elements });
    return call(c, "save_document", { doc_id: id, output_path: out });
  }
  if (tool === "dayoun" || tool === "flamingo") {
    const id = JSON.parse(await call(c, "create_document", { title: blocks[0].text, file_path: out })).doc_id;
    let idx = 0, ti = 0;
    for (const b of blocks) {
      if (b.type === "table") {
        const rows = [b.headers, ...b.rows];
        await call(c, "insert_table", { doc_id: id, section_index: 0, after_index: idx, rows: rows.length, cols: b.headers.length }); idx++;
        for (let r = 0; r < rows.length; r++) for (let k = 0; k < rows[r].length; k++)
          await call(c, "update_table_cell", { doc_id: id, section_index: 0, table_index: ti, row: r, col: k, text: rows[r][k] });
        ti++;
      } else { await call(c, "insert_paragraph", { doc_id: id, section_index: 0, after_index: idx, text: b.text }); idx++; }
    }
    return call(c, "save_document", { doc_id: id, output_path: out });
  }
  throw new Error("모르는 도구");
}
const raw = `raw/t4_make_${tool}.jsonl`; fs.writeFileSync(raw, "");
let c = await start();
const ids = fs.readdirSync("t4/manuscripts").filter(f => f.endsWith(".md")).map(f => f.slice(0, -3)).sort();
// 데우기: 첫 원고를 한 번 만들고 지움
try { await make(c, fs.readFileSync(`t4/manuscripts/${ids[0]}.md`, "utf8"), JSON.parse(fs.readFileSync(`t4/blocks/${ids[0]}.json`)), `${W}/_warm.hwpx`); } catch (e) {}
for (const f of fs.readdirSync(W)) if (f.startsWith("_warm")) fs.rmSync(`${W}/${f}`);
for (const id of ids) {
  const md = fs.readFileSync(`t4/manuscripts/${id}.md`, "utf8"); const blocks = JSON.parse(fs.readFileSync(`t4/blocks/${id}.json`));
  const out = `${W}/${id}.hwpx`; if (fs.existsSync(out)) fs.rmSync(out);
  const t0 = performance.now(); let rec;
  try {
    const r = await Promise.race([make(c, md, blocks, out), new Promise((_, j) => setTimeout(() => j(new Error("TIMEOUT")), TIMEOUT + 1000))]);
    // 도구가 다른 이름으로 저장했으면 결과 글에서 경로를 찾음
    let file = out;
    if (!fs.existsSync(out)) { const m = String(r).match(/(\/[^"\s]+?\.hwpx)/); if (m && fs.existsSync(m[1])) { fs.copyFileSync(m[1], out); } }
    rec = { id, ok: fs.existsSync(out), ms: Math.round(performance.now() - t0), msg: String(r).slice(0, 300) };
  } catch (e) {
    rec = { id, ok: false, timeout: /TIMEOUT/.test(e.message), ms: Math.round(performance.now() - t0), err: String(e.message).slice(0, 400) };
    if (rec.timeout) { try { await c.close(); } catch {} c = await start(); }
  }
  rec.load = os.loadavg()[0].toFixed(2);
  fs.appendFileSync(raw, JSON.stringify(rec) + "\n");
}
await c.close().catch(() => {}); console.log("t4", tool, "끝"); process.exit(0);
