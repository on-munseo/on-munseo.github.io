# claw-hwp create.js 로 만들기(어댑터): 제목은 append_heading, 문단은 append_paragraph, 표는 append_table. 사용: python claw_make.py blocks.json out.hwpx
import shutil, json, sys, subprocess, os
B = json.load(open(sys.argv[1])); ops = [{"type": "setup_document", "page_size": "a4", "orientation": "portrait"}]
for b in B:
    if b["type"] == "heading": ops.append({"type": "append_heading", "level": b["level"], "text": b["text"]})
    elif b["type"] == "table": ops.append({"type": "append_table", "headers": b["headers"], "rows": b["rows"]})
    else: ops.append({"type": "append_paragraph", "text": b["text"]})
C = "tools/src/DoHyun468_claw-hwp/plugins/claw-hwp/skills/hwp/scripts/create.js"
p = subprocess.run([(shutil.which("node") or "node"), C], input=json.dumps({"path": sys.argv[2], "operations": ops}, ensure_ascii=False), capture_output=True, text=True, timeout=60)
print(p.stdout[-500:]); sys.stderr.write(p.stderr[-500:])
r = json.loads(p.stdout.strip().split("\n")[-1]) if p.stdout.strip() else {}
sys.exit(0 if r.get("status") == "success" else 1)
