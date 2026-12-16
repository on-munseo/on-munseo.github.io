# T5 채점 — XML 을 직접 읽어 전후 비교. python score_t5.py <도구...>
# 바뀜: 새 문장이 있고 옛 문장이 없다. 목표 문단: 옛 문단 글에서 그 문장만 바뀐 글과 같다.
# 나머지: 목표 밖 문단(표 칸 문단 포함) 글이 모두 그대로(다중집합). 수: 문단·표·글자 모양(charPr) 수가 같다. 유효: 압축·XML·python-hwpx 열기.
import json, os, re, sys, zipfile, statistics
from collections import Counter
from lxml import etree
sys.path.insert(0, os.path.dirname(__file__))
from score_t4 import opens  # noqa (같은 열림 검사)
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"; HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
def info(p):
    z = zipfile.ZipFile(p); P = []; nt = 0
    for n in sorted([x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)], key=lambda n: int(re.findall(r"\d+", n)[-1])):
        root = etree.fromstring(z.read(n), etree.XMLParser(huge_tree=True))
        nt += sum(1 for _ in root.iter(HP + "tbl"))
        for para in root.iter(HP + "p"):
            P.append("".join("".join(t.itertext()) for r in para.findall(HP + "run") for t in r.findall(HP + "t")))
    h = etree.fromstring(z.read("Contents/header.xml"))
    return P, nt, sum(1 for _ in h.iter(HH + "charPr"))
def main():
    tasks = {json.loads(l)["id"]: json.loads(l) for l in open("lists/t5_tasks.jsonl")}
    summ = {}
    for tool in sys.argv[1:]:
        R = {json.loads(l)["id"]: json.loads(l) for l in open(f"raw/t5_{tool}.jsonl")}
        rows = []
        for i, t in tasks.items():
            r = R[i]; row = {"id": i, "made": r["ok"], "ms": r.get("ms")}
            if r["ok"]:
                out = f"t5/out/{tool}/{i}.hwpx"; ok, why = opens(out); row["valid"] = ok
                if ok:
                    P0, t0, c0 = info(t["file"]); P1, t1, c1 = info(out)
                    tgt = next(k for k, x in enumerate(P0) if t["find"] in x); exp = P0[tgt].replace(t["find"], t["to"])
                    full1 = "\n".join(P1)
                    row["changed"] = t["to"] in full1 and t["find"] not in full1
                    row["target_exact"] = exp in P1
                    rest0 = Counter(P0[:tgt] + P0[tgt + 1:]); rest1 = Counter(P1); rest1[exp] -= 1
                    kept = sum((rest0 & rest1).values()) / max(1, sum(rest0.values()))
                    row["rest_kept"] = round(kept, 4); row["rest_all"] = kept == 1.0
                    row["same_counts"] = (len(P0), t0, c0) == (len(P1), t1, c1); row["counts"] = [len(P0), len(P1), t0, t1, c0, c1]
                else: row["why"] = why
            else: row["why"] = (r.get("err") or r.get("msg") or "")[:150]
            row["success"] = bool(row.get("valid") and row.get("changed") and row.get("target_exact") and row.get("rest_all") and row.get("same_counts"))
            rows.append(row)
        n = len(rows); g = lambda k: sum(1 for x in rows if x.get(k))
        summ[tool] = {"n": n, "made": g("made"), "valid": g("valid"), "changed": g("changed"), "target_exact": g("target_exact"), "rest_all": g("rest_all"), "same_counts": g("same_counts"), "success": g("success"),
                      "rest_kept_mean": statistics.mean([x.get("rest_kept", 0) for x in rows]), "ms_median": statistics.median([x["ms"] for x in rows if x.get("ms") is not None and x["made"]] or [0]),
                      "fail_examples": [(x["id"], x.get("why") or {k: x.get(k) for k in ("changed", "target_exact", "rest_all", "same_counts")}) for x in rows if not x["success"]][:4]}
        with open(f"raw/score_t5_{tool}.jsonl", "w") as f:
            for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    json.dump(summ, open("raw/score_t5_summary_raw.json", "w"), ensure_ascii=False, indent=1)
    print(f"{'도구':12} 만듦 유효 바뀜 목표문단 나머지그대로 수같음 모두맞음 시간ms")
    for t, s in sorted(summ.items(), key=lambda x: -x[1]["success"]):
        print(f"{t:12} {s['made']:3} {s['valid']:3} {s['changed']:3} {s['target_exact']:5} {s['rest_all']:7} {s['same_counts']:6} {s['success']:6}  {s['ms_median']}")

if __name__ == "__main__": main()
