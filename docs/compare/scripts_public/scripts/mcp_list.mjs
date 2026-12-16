// 사용: node scripts/mcp_list.mjs <서버이름>  — 도구 목록과 입력 꼴을 내놓는다
import { Client } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../tools/npm_bench/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import fs from "fs";
import { S } from "./servers.mjs";
const name = process.argv[2]; const s = S[name];
const t = new StdioClientTransport({ command: s.cmd, args: s.args, stderr: "ignore", env: { ...process.env, ...(s.env || {}) } });
const c = new Client({ name: "bench", version: "1" });
await c.connect(t);
const info = c.getServerVersion();
const r = await c.listTools();
fs.writeFileSync(`raw/tools_${name}.json`, JSON.stringify({ server: info, tools: r.tools }, null, 1));
console.log(name, JSON.stringify(info), r.tools.length, "tools");
console.log(r.tools.map(x => x.name).join(" "));
await c.close();
