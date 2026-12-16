// MCP 서버를 띄우는 명령 — 경로는 모두 이 묶음 폴더 기준(tools/ 안에 설치).
// 문서가 다른 폴더에 있으면 환경변수 BENCH_DOCS 에 그 폴더를 적는다(hwpx-mcp-server 는 허락한 폴더만 읽는다).
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
const root = fileURLToPath(new URL("..", import.meta.url));
const docs = path.resolve(process.env.BENCH_DOCS || path.join(root, "docs"));
const dirs = [docs, "work", "t7/files", "t4/out"].map(p => path.resolve(root, p));
for (const d of dirs) fs.mkdirSync(d, { recursive: true });   // 허락한 폴더가 하나라도 없으면 hwpx-mcp-server 가 바로 꺼진다
const roots = JSON.stringify(dirs);
const node = (...a) => ({ cmd: "node", args: a });
export const S = {
  treesoop: node("tools/npm_treesoop/node_modules/hwp-mcp/dist/server.js"),
  airmang: { cmd: "tools/venv_hwpx_mcp_server/bin/hwpx-mcp-server", args: [], env: { HWPX_AUTOMATION_WORKSPACE_ROOTS: roots } },
  airmang_ingest: { cmd: "tools/venv_airmang_ingest/bin/hwpx-mcp-server", args: [], env: { HWPX_AUTOMATION_WORKSPACE_ROOTS: roots } },
  dayoun: node("tools/build_dayoun/mcp-server/dist/index.js"),
  flamingo: node("tools/npm_flamingo/node_modules/hwpx-mcp-server/dist/index.js"),
  kordoc: node("tools/npm_kordoc/node_modules/kordoc/dist/mcp.js"),
  on: node("tools/npm_on/node_modules/on-munseo-local/local/main.js"),
  jkf87hwp: { cmd: "tools/venv_jkf87hwp/bin/hwp-mcp", args: [] },
};
