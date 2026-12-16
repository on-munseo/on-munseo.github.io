# T5 과제 만들기 — T1 표본에서 씨앗 1215 로 섞어 앞에서부터 20개 문서. 문서마다 본문(표 밖) 문단의 첫 문장(「다.」로 끝, 20~120자)
# 가운데 문서 전체에서 한 번만 나오는 것을 고른다. 지시: 그 문장을 「겨루기 시험으로 바꾼 문장 NN번입니다.」로 바꿔라.
import json, random, re, zipfile
from lxml import etree
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
def paras(path):
    z = zipfile.ZipFile(path); out = []
    for n in sorted([x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)], key=lambda n: int(re.findall(r"\d+", n)[-1])):
        root = etree.fromstring(z.read(n), etree.XMLParser(huge_tree=True))
        for p in root.iter(HP + "p"):
            intable = any(a.tag == HP + "tc" for a in p.iterancestors())
            runs = []
            for r in p.findall(HP + "run"):
                runs.append("".join("".join(t.itertext()) for t in r.findall(HP + "t")))
            out.append({"text": "".join(runs), "runs": runs, "intable": intable})
    return out
docs = [json.loads(l) for l in open("lists/t1_hwpx.jsonl")]
rnd = random.Random(1215); rnd.shuffle(docs)
tasks = []
for d in docs:
    P = paras(d["file"]); full = "\n".join(p["text"] for p in P)
    pick = None
    for p in P:
        if p["intable"]: continue
        m = re.match(r"\s*(.{20,120}?다\.)", p["text"])
        if not m: continue
        s = m.group(1).strip()
        if full.count(s) == 1 and "=" not in s:
            # 이 문장이 몇 개 런에 걸쳤나(여러 런이면 글자 모양이 바뀌는 자리에 걸친 어려운 경우)
            pos = p["text"].find(s); acc = 0; touched = 0
            for r in p["runs"]:
                if acc < pos + len(s) and acc + len(r) > pos and r: touched += 1
                acc += len(r)
            pick = {"find": s, "runs": touched}; break
    if pick:
        k = len(tasks) + 1
        tasks.append({"id": d["id"], "file": d["file"], "find": pick["find"], "to": f"겨루기 시험으로 바꾼 문장 {k:02d}번입니다.", "runs_spanned": pick["runs"]})
    if len(tasks) == 20: break
with open("lists/t5_tasks.jsonl", "w") as f:
    for t in tasks: f.write(json.dumps(t, ensure_ascii=False) + "\n")
print(len(tasks), "여러 런에 걸친 문장", sum(t["runs_spanned"] > 1 for t in tasks))
for t in tasks[:5]: print(t["id"], t["runs_spanned"], t["find"][:60])
