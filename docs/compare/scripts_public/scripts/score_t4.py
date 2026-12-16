# T4 채점 — python score_t4.py
# 1) 열림: 압축이 풀리고 모든 XML 이 바르게 읽히며 python-hwpx 가 연다
# 2) 글 재현율: 원고 글자(빈칸·마크다운 기호 # | * - 뺌)를 세 리더(python-hwpx·kordoc·On 문서)로 다시 읽은 글과 견줌 — 리더 셋 평균
#    같은 방식으로 한글·숫자·기호(□○※㎡℃ 등) 따로
# 3) 표 보존: 원고 표(머리 줄 포함 행·열)와 같은 행·열에 글이 50% 넘게 겹치는 표가 HWPX 안(hp:tbl)에 있으면 보존
# 4) 제목 모양: 문서 제목(#)과 장 제목(##) 글이 든 문단의 글자 모양(크기·굵기·글꼴)이 본문 첫 「○」 줄과 다르면 「다름」
import json, os, re, sys, zipfile, glob, statistics
from collections import Counter
from lxml import etree
sys.path.insert(0, os.path.dirname(__file__))
from make_gt_tables import tables_of
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"; HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
DROP = re.compile(r"[\s#|*`>\-]")
def chars(t): return DROP.sub("", t)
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
def manuscript_text(md):
    L = [l for l in md.split("\n") if not re.fullmatch(r"\s*\|?(\s*:?-{2,}:?\s*\|)+\s*:?-*:?\s*\|?\s*", l)]
    return "\n".join(L)
def rec(a, b):
    ca, cb = Counter(a), Counter(b); return sum((ca & cb).values()) / max(1, sum(cb.values()))
def opens(p):
    try:
        z = zipfile.ZipFile(p); bad = z.testzip()
        if bad: return False, f"압축 깨짐 {bad}"
        for n in z.namelist():
            if n.endswith(".xml") or n.endswith(".hpf"):
                etree.fromstring(z.read(n))
        from hwpx import HwpxDocument
        HwpxDocument.open(p)
        return True, ""
    except Exception as e: return False, (type(e).__name__ + ": " + str(e))[:200]
def charpr_map(z):
    h = etree.fromstring(z.read("Contents/header.xml")); M = {}
    for cp in h.iter(HH + "charPr"):
        fr = cp.find(HH + "fontRef")
        M[cp.get("id")] = (cp.get("height"), cp.find(HH + "bold") is not None, fr.get("hangul") if fr is not None else None)
    return M
def para_looks(z):
    M = charpr_map(z); out = []
    for n in sorted(x for x in z.namelist() if re.match(r"Contents/section\d+\.xml", x)):
        root = etree.fromstring(z.read(n))
        for p in root.iter(HP + "p"):
            txt = ""; looks = Counter()
            for run in p.findall(HP + "run"):
                t = "".join("".join(x.itertext()) for x in run.findall(HP + "t"))
                if t.strip(): looks[M.get(run.get("charPrIDRef"))] += len(t.strip()); txt += t
            if txt.strip(): out.append((re.sub(r"\s", "", txt), looks.most_common(1)[0][0]))
    return out
def heading_diff(p, md):
    z = zipfile.ZipFile(p); P = para_looks(z)
    heads = [re.sub(r"\s", "", m) for m in re.findall(r"^#{1,2}\s+(.*)$", md, flags=re.M)]
    body = next(re.sub(r"\s", "", l.strip()) for l in md.split("\n") if l.strip().startswith("○"))
    def look_of(t):
        core = re.sub(r"^[ⅠⅡⅢⅣⅤ]\.?", "", t)  # 장 번호는 도구가 따로 그리기도 해서 뺀 글로 찾음
        for txt, lk in P:
            if core and core in txt and len(txt) <= len(core) + 15: return lk
        return None
    bl = None
    for txt, lk in P:
        if body[1:20] in txt: bl = lk; break
    res = []
    for h in heads:
        hl = look_of(h)
        res.append(hl is not None and bl is not None and hl != bl)
    return res, bl is not None
def main():
    makers = sorted(set(json.loads(l)["id"].split("__")[0] for l in open("lists/t4_outputs.jsonl")))
    R = {}
    for rd in ("pyhwpx", "kordoc", "on"):
        for l in open(f"raw/t4r_{rd}.jsonl"):
            r = json.loads(l); R[(rd, r["id"])] = r
    summ = {}; per = []
    for t in makers:
        mk = {json.loads(l)["id"]: json.loads(l) for l in open(f"raw/t4_make_{t}.jsonl")}
        n_ok = n_open = 0; recs = {"all": [], "hangul": [], "digit": [], "sym": []}; tb_ok = tb_all = 0; hd = []; times = []; reasons = []
        for i in sorted(mk):
            m = mk[i]; md = open(f"t4/manuscripts/{i}.md").read(); ref = chars(manuscript_text(md))
            row = {"tool": t, "id": i, "made": m["ok"]}
            if not m["ok"]: reasons.append(m.get("err") or m.get("msg", "")[:100]); per.append(row); continue
            n_ok += 1; times.append(m["ms"]); p = f"t4/out/{t}/{i}.hwpx"
            ok, why = opens(p); row["opens"] = ok; n_open += ok
            if not ok: reasons.append(why); per.append(row); continue
            rs = {"all": [], "hangul": [], "digit": [], "sym": []}
            for rd in ("pyhwpx", "kordoc", "on"):
                r = R.get((rd, f"{t}__{i}")); txt = norm(open(f"out/t4r/{rd}/{t}__{i}.txt").read()) if r and r.get("ok") else ""
                got = chars(txt)
                rs["all"].append(rec(got, ref))
                rs["hangul"].append(rec(re.findall(r"[가-힣]", got), re.findall(r"[가-힣]", ref)))
                rs["digit"].append(rec(re.findall(r"[0-9]", got), re.findall(r"[0-9]", ref)))
                sy = lambda s: re.findall(r"[□○※㎡℃㎜①②③「」～~·→%Ⅰ-Ⅳ☎]", s)
                rs["sym"].append(rec(sy(got), sy(ref)))
            for k in rs: recs[k].append(statistics.mean(rs[k]))
            row["recall_by_reader"] = [round(x, 4) for x in rs["all"]]
            # 표
            out_t = [x for x in tables_of(p)]
            mt = [[l.strip().strip("|").split("|") for l in blk.strip().split("\n") if not re.fullmatch(r"\s*\|?(\s*:?-{2,}:?\s*\|)+\s*:?-*:?\s*\|?\s*", l)] for blk in re.findall(r"((?:^\|.*\n?)+)", md, flags=re.M)]
            for tb in mt:
                tb_all += 1; R_, C_ = len(tb), len(tb[0]); want = Counter(chars("".join("".join(r) for r in tb)))
                hit = any(o["rows"] == R_ and o["cols"] == C_ and rec(chars("".join(c["text"] for c in o["cells"])), "".join(want.elements())) > 0.5 for o in out_t)
                tb_ok += hit
            # 제목 모양
            try:
                h, found_body = heading_diff(p, md); hd += h; row["heading_diff"] = h
            except Exception as e: row["heading_err"] = str(e)[:100]
            per.append(row)
        mean = lambda x: statistics.mean(x) if x else None
        summ[t] = {"made": n_ok, "opens": n_open, "recall": mean(recs["all"]), "recall_hangul": mean(recs["hangul"]), "recall_digit": mean(recs["digit"]), "recall_sym": mean(recs["sym"]),
                   "tables_kept": tb_ok, "tables_total": tb_all, "heading_diff": sum(hd), "heading_total": len(hd), "ms_median": statistics.median(times) if times else None, "reasons": reasons[:3]}
    json.dump({"tools": summ}, open("raw/score_t4_summary_raw.json", "w"), ensure_ascii=False, indent=1)
    with open("raw/score_t4.jsonl", "w") as f:
        for r in per: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{'도구':12} 만듦 열림 글재현 한글 숫자 기호 표보존 제목다름 시간ms")
    for t, s in sorted(summ.items(), key=lambda x: -(x[1]["recall"] or 0)):
        print(f"{t:12} {s['made']:3} {s['opens']:3} {(s['recall'] or 0)*100:6.1f} {(s['recall_hangul'] or 0)*100:5.1f} {(s['recall_digit'] or 0)*100:5.1f} {(s['recall_sym'] or 0)*100:5.1f} {s['tables_kept']:3}/{s['tables_total']} {s['heading_diff']:3}/{s['heading_total']} {s['ms_median']}")
if __name__ == "__main__": main()
