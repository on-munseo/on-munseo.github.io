# T6 채점 — python score_t6.py <도구...>
# 제 칸: 정답 칸(표 차례·행·열) 글에 값이 들어 있음(빈칸·기호 무시하고 견줌). 다른 글: 정답 칸 밖의 모든 표 칸 글과 표 밖 문단 글이 원본과 같음.
import json, os, re, sys, zipfile, statistics
from lxml import etree
sys.path.insert(0, os.path.dirname(__file__))
from make_gt_tables import tables_of
from score_t4 import opens
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
N = lambda s: re.sub(r"[^0-9A-Za-z가-힣@]", "", s)
def same_label_fill(old, new, fields):
    # 같은 이름의 다른 빈칸을 채운 것: 옛 글에 그 이름이 있고, 새 글에서 그 값 하나를 빼면 옛 글과 같음(빈칸 무시)
    for f in fields:
        k = N(f["label"]).lower()
        if k and k in N(old).lower() and f["value"] in new and N(new.replace(f["value"], "", 1)) == N(old): return True
    return False
def body_paras(p):
    z = zipfile.ZipFile(p); out = []
    for n in sorted([x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)]):
        for para in etree.fromstring(z.read(n), etree.XMLParser(huge_tree=True)).iter(HP + "p"):
            if any(a.tag == HP + "tc" for a in para.iterancestors()): continue
            out.append("".join("".join(t.itertext()) for r in para.findall(HP + "run") for t in r.findall(HP + "t")))
    return out
def main():
    tasks = [json.loads(l) for l in open("lists/t6_tasks.jsonl")]
    summ = {}
    for tool in sys.argv[1:]:
        R = {json.loads(l)["id"]: json.loads(l) for l in open(f"raw/t6_{tool}.jsonl")}
        rows = []; F = Fok = 0
        for t in tasks:
            r = R[t["id"]]; row = {"id": t["id"], "made": r["ok"], "ms": r.get("ms"), "fields": len(t["fields"])}
            F += len(t["fields"])
            if r["ok"]:
                out = f"t6/out/{tool}/{t['id']}.hwpx"; ok, why = opens(out); row["valid"] = ok
                if ok:
                    T0, T1 = tables_of(t["file"]), tables_of(out)
                    cell = lambda T, ti, rr, cc: next((c["text"] for c in T[ti]["cells"] if (c["r"], c["c"]) == (rr, cc)), None) if ti < len(T) else None
                    hit = [bool(cell(T1, *f["target"]) is not None and N(f["value"]) in N(cell(T1, *f["target"]))) for f in t["fields"]]
                    row["filled"] = sum(hit); Fok += sum(hit); row["miss"] = [f["label"] for f, h in zip(t["fields"], hit) if not h]
                    tg = set(tuple(f["target"]) for f in t["fields"])
                    same = tot = extra = 0
                    if len(T0) == len(T1):
                        for ti, (a, b) in enumerate(zip(T0, T1)):
                            bm = {(c["r"], c["c"]): c["text"] for c in b["cells"]}
                            for c in a["cells"]:
                                if (ti, c["r"], c["c"]) in tg: continue
                                tot += 1; nt = bm.get((c["r"], c["c"]))
                                if nt == c["text"]: same += 1
                                elif nt is not None and same_label_fill(c["text"], nt, t["fields"]): same += 1; extra += 1
                    else: tot = 1
                    bp0, bp1 = body_paras(t["file"]), body_paras(out)
                    bsame = len(bp0) == len(bp1)
                    if bsame:
                        for x, y in zip(bp0, bp1):
                            if x == y: continue
                            if same_label_fill(x, y, t["fields"]): extra += 1
                            else: bsame = False
                    row["extra_same_label"] = extra
                    row["others_same"] = same == tot and bsame; row["cells_same_ratio"] = round(same / max(tot, 1), 4); row["tables"] = [len(T0), len(T1)]
                else: row["why"] = why
            else: row["why"] = (r.get("err") or r.get("msg") or "")[:150]
            rows.append(row)
        g = lambda k: sum(1 for x in rows if x.get(k))
        summ[tool] = {"forms": len(tasks), "made": g("made"), "valid": g("valid"), "fields": F, "filled": Fok, "others_same": g("others_same"),
                      "extra_same_label": sum(x.get("extra_same_label", 0) for x in rows), "all_ok": sum(1 for x in rows if x.get("valid") and x.get("filled") == x["fields"] and x.get("others_same")),
                      "ms_median": statistics.median([x["ms"] for x in rows if x.get("made")] or [0])}
        with open(f"raw/score_t6_{tool}.jsonl", "w") as f:
            for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    json.dump(summ, open("raw/score_t6_summary_raw.json", "w"), ensure_ascii=False, indent=1)
    print(f"{'도구':12} 만듦 유효 제칸(값) 다른글그대로 서식모두맞음 시간ms 같은이름다른빈칸")
    for t, s in sorted(summ.items(), key=lambda x: -x[1]["filled"]):
        print(f"{t:12} {s['made']:3} {s['valid']:3} {s['filled']:3}/{s['fields']} {s['others_same']:6} {s['all_ok']:8}  {s['ms_median']}  {s['extra_same_label']}")

if __name__ == "__main__": main()
