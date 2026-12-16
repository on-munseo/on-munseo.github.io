# 한 문서의 정답 표와 도구 표 모양을 나란히 — python show_tables.py <id> <도구>
import json, sys, re, os
sys.argv_ = sys.argv; i, tool = sys.argv[1], sys.argv[2]
sys.argv = ["x"]  # score_tables 의 main 이 돌지 않게
src = open(os.path.join(os.path.dirname(__file__), "score_tables.py")).read().replace("\nmain()\n", "\n")
exec(src)
G = {json.loads(l)["id"]: json.loads(l) for l in open("gt/tables_t1.jsonl")}
for t in G[i]["tables"]: print("정답", t["rows"], "x", t["cols"], "깊이", t["depth"], "|", " / ".join(c["text"][:12] for c in t["cells"][:5]))
txt = norm(open(f"out/t1/{tool}/{i}.txt").read())
for t in tables_in(txt): print(tool, t["rows"], "x", t["cols"], "|", t["text"][:70].replace("\n", " "))
