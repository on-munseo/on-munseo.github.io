# T4 원고(마크다운)를 덩이로 — 마크다운을 바로 받지 않는 도구에 넘길 때 씀(어댑터): 제목(# 단계)·문단·표(머리 줄+줄)
import json, glob, os, re
for p in sorted(glob.glob("t4/manuscripts/*.md")):
    B = []; tbl = None
    for l in open(p).read().split("\n"):
        s = l.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells): continue
            if tbl is None: tbl = {"type": "table", "headers": cells, "rows": []}; B.append(tbl)
            else: tbl["rows"].append(cells)
            continue
        tbl = None
        if not s: continue
        m = re.match(r"(#+)\s+(.*)", s)
        if m: B.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2)})
        else: B.append({"type": "para", "text": s})
    json.dump(B, open(f"t4/blocks/{os.path.basename(p)[:-3]}.json", "w"), ensure_ascii=False, indent=0)
print("ok")
