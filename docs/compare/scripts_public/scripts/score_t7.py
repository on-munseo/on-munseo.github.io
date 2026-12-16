# T7 채점 — 형식마다 한글 음절 F1(T1 과 같은 셈)과 숫자 재현율. python score_t7.py <도구...>
import json, re, sys, os, statistics
from collections import Counter
H = re.compile(r"[가-힣]"); D = re.compile(r"[0-9]")
def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
def norm(t):
    s = t.strip()
    if s[:1] in "{[":
        try: return "\n".join(strings(json.loads(s)))
        except Exception: pass
    return t
def bag(a, b): ca, cb = Counter(a), Counter(b); return sum((ca & cb).values()), sum(ca.values()), sum(cb.values())
summ = {}
for tool in sys.argv[1:]:
    R = {json.loads(l)["id"]: json.loads(l) for l in open(f"raw/t7_{tool}.jsonl")}
    summ[tool] = {}
    for fmt in ("pdf", "docx", "xlsx", "pptx"):
        M = A = B = Md = Bd = 0; fail = 0; ms = []; err = None
        for i, r in R.items():
            if not i.startswith(fmt): continue
            gt = open(f"t7/gt/{i}.txt").read(); txt = ""
            if r.get("ok"): txt = norm(open(f"out/t7/{tool}/{i}.txt").read()); ms.append(r["ms"])
            else: fail += 1; err = err or (r.get("err") or "")[:120]
            m, a, b = bag(H.findall(txt), H.findall(gt)); M += m; A += a; B += b
            m, a, b = bag(D.findall(txt), D.findall(gt)); Md += m; Bd += b
        rec = M / B if B else 0; pre = M / A if A else 0; f1 = 2 * rec * pre / (rec + pre) if rec + pre else 0
        summ[tool][fmt] = {"f1": f1, "recall": rec, "precision": pre, "digit_recall": Md / Bd if Bd else 0, "fail": fail, "ms_median": statistics.median(ms) if ms else None, "err": err}
json.dump(summ, open("raw/score_t7_summary_raw.json", "w"), ensure_ascii=False, indent=1)
for t, s in summ.items():
    print(t, " | ".join(f"{k}: F1 {v['f1']*100:.1f} 숫자 {v['digit_recall']*100:.1f} 실패 {v['fail']}" for k, v in s.items()))
