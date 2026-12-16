# 읽기 채점 — python score_read.py <과제> <목록.jsonl> <도구...>
# 정답 = 짝 PDF 에서 pdfminer.six 로 꺼낸 글. 비교 = 한글 음절(가-힣) 다중집합(글자 묶음)의 재현율·정밀도·F1.
# 보조 = 한글만 이은 줄의 두 음절 묶음(차례 반영). 도구 결과가 JSON 이면 모든 글 값을 이어 붙여 본다(도구 차별 없음).
# 정답 한글이 20자 미만인 문서(영문 보도자료 등)는 채점에서 뺀다(뺀 수를 적음). 실패·시간 넘김은 빈 결과로 셈.
import json, re, sys, os, statistics
from collections import Counter
H = re.compile(r"[가-힣]")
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
def syl(t): return H.findall(t)
def bag_score(a, b):  # a=도구, b=정답
    ca, cb = Counter(a), Counter(b); m = sum((ca & cb).values())
    return m, sum(ca.values()), sum(cb.values())
def pct(x, q):
    x = sorted(x); 
    if not x: return None
    k = min(len(x) - 1, max(0, int(round(q * (len(x) - 1))))); return x[k]
def main():
    task, lst, tools = sys.argv[1], sys.argv[2], sys.argv[3:]
    docs = [json.loads(l) for l in open(lst)]
    gts = {d["id"]: syl(open(f"gt/pdf_{d['id']}.txt").read()) for d in docs}
    use = [d for d in docs if len(gts[d["id"]]) >= 20]
    # 짝 어긋남 빼기: 짝 PDF 한글이 「글을 돌려준 모든 도구 결과 한글 수의 가운데 값」의 3배 넘거나 1/3 밑이면
    # 다른 문서(예: 보도자료 HWP 에 감사 보고서 전문 PDF 가 짝)로 보고 뺀다 — 모든 도구에 똑같이.
    mism = []
    for d in list(use):
        ns = []
        for tool in tools:
            p = f"out/{task}/{tool}/{d['id']}.txt"
            if os.path.exists(p):
                n = len(syl(norm(open(p).read())))
                if n: ns.append(n)
        if ns:
            med = statistics.median(ns); g = len(gts[d["id"]])
            if g > 3 * med or g * 3 < med: mism.append({"id": d["id"], "gt": g, "median_tool": med}); use.remove(d)
    json.dump(mism, open(f"lists/{task}_excluded_mismatch.json", "w"), ensure_ascii=False, indent=1)
    summ = {}
    for tool in tools:
        rf = f"raw/{task}_{tool}.jsonl"
        if not os.path.exists(rf): continue
        R = {}
        for l in open(rf):
            r = json.loads(l); R[r["id"]] = r
        M = A = B = 0; M2 = A2 = B2 = 0; f1s = []; per = []
        fail = to = empty = missing = 0; times = []
        for d in use:
            r = R.get(d["id"])
            if r is None: missing += 1; continue
            txt = ""
            if r.get("ok"):
                p = f"out/{task}/{tool}/{d['id']}.txt"
                txt = norm(open(p).read()) if os.path.exists(p) else ""
                times.append(r["ms"])
            elif r.get("timeout"): to += 1
            else: fail += 1
            a = syl(txt); b = gts[d["id"]]
            if r.get("ok") and not a: empty += 1
            m, na, nb = bag_score(a, b); M += m; A += na; B += nb
            bg = lambda s: [s[i] + s[i + 1] for i in range(len(s) - 1)]
            m2, na2, nb2 = bag_score(bg(a), bg(b)); M2 += m2; A2 += na2; B2 += nb2
            rec = m / nb if nb else 0; pre = m / na if na else 0; f1 = 2 * rec * pre / (rec + pre) if rec + pre else 0
            f1s.append(f1)
            per.append({"id": d["id"], "ok": r.get("ok"), "timeout": r.get("timeout", False), "err": r.get("err"), "recall": round(rec, 4), "precision": round(pre, 4), "f1": round(f1, 4), "n_tool": na, "n_gt": nb, "ms": r["ms"]})
        if missing == len(use): continue
        rec = M / B if B else 0; pre = M / A if A else 0; f1 = 2 * rec * pre / (rec + pre) if rec + pre else 0
        rec2 = M2 / B2 if B2 else 0; pre2 = M2 / A2 if A2 else 0
        summ[tool] = {"n": len(use) - missing, "missing": missing, "recall": rec, "precision": pre, "f1": f1, "macro_f1": statistics.mean(f1s) if f1s else 0,
                      "bigram_recall": rec2, "bigram_precision": pre2, "fail": fail, "timeout": to, "empty": empty,
                      "ms_median": pct(times, .5), "ms_p95": pct(times, .95)}
        with open(f"raw/score_{task}_{tool}.jsonl", "w") as f:
            for p in per: f.write(json.dumps(p, ensure_ascii=False) + "\n")
    json.dump({"task": task, "n_docs": len(docs), "n_scored": len(use), "excluded_total": len(docs) - len(use), "excluded_mismatch": mism, "tools": summ}, open(f"raw/summary_{task}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{task}: 문서 {len(docs)}, 채점 {len(use)} (정답 한글 20자 미만·짝 어긋남 {len(docs)-len(use)}개 뺌, 그중 짝 어긋남 {len(mism)})")
    print(f"{'도구':18} {'n':>4} {'재현':>6} {'정밀':>6} {'F1':>6} {'문서F1':>6} {'2음절재현':>8} {'실패':>4} {'넘김':>4} {'빈':>4} {'가운데ms':>8} {'95%ms':>7}")
    for t, s in sorted(summ.items(), key=lambda x: -x[1]["f1"]):
        print(f"{t:18} {s['n']:4} {s['recall']*100:6.1f} {s['precision']*100:6.1f} {s['f1']*100:6.1f} {s['macro_f1']*100:6.1f} {s['bigram_recall']*100:8.1f} {s['fail']:4} {s['timeout']:4} {s['empty']:4} {s['ms_median'] or 0:8} {s['ms_p95'] or 0:7}")
main()
