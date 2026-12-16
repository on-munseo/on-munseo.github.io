# 자료 표(2행 2열 이상) 가운데 도구가 모양을 못 맞춘 것 — python table_miss.py <도구> [개수]
import json, sys, os, collections
tool = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 15
sys.argv = ["x"]
exec(open(os.path.join(os.path.dirname(__file__), "score_tables.py")).read().replace("\nmain()\n", "\n"))
G = [json.loads(l) for l in open("gt/tables_t1.jsonl")]
R = {json.loads(l)["id"]: json.loads(l) for l in open(f"raw/t1_{tool}.jsonl")}
kinds = collections.Counter(); ex = []
for d in G:
    if not d["tables"]: continue
    r = R[d["id"]]; txt = norm(open(f"out/t1/{tool}/{d['id']}.txt").read()) if r.get("ok") else ""
    tt = tables_in(txt); keys = [key(t["text"]) for t in tt]; ptr = 0
    for g in d["tables"]:
        gk = key(" ".join(c["text"] for c in g["cells"])); hit = None
        for j in range(ptr, len(tt)):
            if sim(gk, keys[j]) >= 0.5: hit = j; ptr = j + 1; break
        if not (g["rows"] >= 2 and g["cols"] >= 2): continue
        merged = any(c["rs"] > 1 or c["cs"] > 1 for c in g["cells"])
        if hit is None: k = "짝 없음(표로 안 나옴)" + (" 실패문서" if not r.get("ok") else "")
        elif (tt[hit]["rows"], tt[hit]["cols"]) == (g["rows"], g["cols"]): k = "맞음"
        else: k = "모양 다름" + (" 합친칸" if merged else "")
        kinds[k] += 1
        if k != "맞음" and len(ex) < N: ex.append((d["id"], k, f"{g['rows']}x{g['cols']}", f"{tt[hit]['rows']}x{tt[hit]['cols']}" if hit is not None else "-", " / ".join(c["text"][:10] for c in g["cells"][:4])))
print(tool, dict(kinds))
for e in ex: print(*e)
