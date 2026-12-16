# T5 목표 문단 전후 보기 — python t5_show.py <도구> <id>
import json, sys, zipfile, re
from lxml import etree
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
def paras(p):
    z = zipfile.ZipFile(p); P = []
    for n in sorted([x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)]):
        for para in etree.fromstring(z.read(n), etree.XMLParser(huge_tree=True)).iter(HP + "p"):
            P.append("".join("".join(t.itertext()) for r in para.findall(HP + "run") for t in r.findall(HP + "t")))
    return P
tool, i = sys.argv[1:3]
t = next(json.loads(l) for l in open("lists/t5_tasks.jsonl") if json.loads(l)["id"] == i)
P0 = paras(t["file"]); P1 = paras(f"t5/out/{tool}/{i}.hwpx")
k = next(k for k, x in enumerate(P0) if t["find"] in x)
print("기대:", repr(P0[k].replace(t["find"], t["to"])[:200]))
print("결과:", repr(next((x for x in P1 if t["to"] in x), None)[:200] if any(t["to"] in x for x in P1) else None))
