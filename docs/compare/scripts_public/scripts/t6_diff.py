# T6 바뀐 칸 보기 — python t6_diff.py <도구> <id>
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from make_gt_tables import tables_of
from score_t6 import body_paras
tool, i = sys.argv[1:3]
t = next(json.loads(l) for l in open("lists/t6_tasks.jsonl") if json.loads(l)["id"] == i)
T0, T1 = tables_of(t["file"]), tables_of(f"t6/out/{tool}/{i}.hwpx")
tg = {tuple(f["target"]): f["label"] for f in t["fields"]}
for ti, (a, b) in enumerate(zip(T0, T1)):
    bm = {(c["r"], c["c"]): c["text"] for c in b["cells"]}
    for c in a["cells"]:
        nt = bm.get((c["r"], c["c"]))
        if nt != c["text"] or (ti, c["r"], c["c"]) in tg:
            print(("정답칸 " + tg[(ti, c["r"], c["c"])]) if (ti, c["r"], c["c"]) in tg else "다른칸", ti, c["r"], c["c"], repr(c["text"][:40]), "→", repr((nt or "")[:60]))
b0, b1 = body_paras(t["file"]), body_paras(f"t6/out/{tool}/{i}.hwpx")
if b0 != b1: print("표 밖 문단 다름", len(b0), len(b1), [ (x, y) for x, y in zip(b0, b1) if x != y][:3])
