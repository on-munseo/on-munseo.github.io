# T3 표 채점 — python score_tables.py <도구...>
# 도구가 T1 에서 돌려준 읽기 결과(out/t1/<도구>/)에서 표를 찾는다: 마크다운 표(| … |)와 HTML 표(<table>, 표 안 표 포함).
# 정답(gt/tables_t1.jsonl) 표와 문서 차례대로 짝지음(칸 글 겹침 50% 이상인 첫 표), 짝마다 행·열 수 비교.
import json, re, sys, os
from html.parser import HTMLParser
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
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
def clean(x): return re.sub(r"\s|<br>|\*\*|~~|!\[[^\]]*\]\([^)]*\)|&nbsp;", "", x)
class TP(HTMLParser):
    def __init__(s):
        super().__init__(); s.stack = []; s.done = []
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == "table": s.n = getattr(s, "n", 0) + 1; s.stack.append({"rows": [], "cur": None, "cell": None, "start": s.n})
        elif not s.stack: return
        elif tag == "tr": s.stack[-1]["cur"] = []; s.stack[-1]["rows"].append(s.stack[-1]["cur"])
        elif tag in ("td", "th"):
            T = s.stack[-1]
            if T["cur"] is None: T["cur"] = []; T["rows"].append(T["cur"])
            T["cell"] = {"rs": int(a.get("rowspan") or 1), "cs": int(a.get("colspan") or 1), "text": ""}; T["cur"].append(T["cell"])
    def handle_endtag(s, tag):
        if tag == "table" and s.stack:
            T = s.stack.pop(); s.done.append(T)
        elif tag in ("td", "th") and s.stack: s.stack[-1]["cell"] = None
    def handle_data(s, d):
        if s.stack and s.stack[-1]["cell"] is not None: s.stack[-1]["cell"]["text"] += d
def html_tables(text):
    p = TP(); p.feed(text); out = []
    for T in sorted(p.done, key=lambda T: T["start"]):
        occ = set(); width = 0
        for r, row in enumerate(T["rows"]):
            c = 0
            for cell in row:
                while (r, c) in occ: c += 1
                for i in range(cell["rs"]):
                    for j in range(cell["cs"]): occ.add((r + i, c + j))
                c += cell["cs"]
            width = max([width] + [cc + 1 for (rr, cc) in occ if rr == r])
        out.append({"rows": len(T["rows"]), "cols": width, "text": " ".join(c["text"] for row in T["rows"] for c in row), "rows_ne": sum(1 for row in T["rows"] if any(clean(c["text"]) for c in row))})
    return out
SEP = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
def md_tables(text):
    # 돌려줌: (시작 자리, 표) 목록
    out = []; block = []; off = 0; start = [0]
    def flush():
        if len(block) >= 2 and any(SEP.match(l.strip()) for l in block[:3]):
            rows = [l for l in block if not SEP.match(l.strip())]
            cells = [re.split(r"(?<!\\)\|", l.strip().strip("|")) for l in rows]
            out.append((start[0], {"rows": len(rows), "cols": max(len(c) for c in cells), "text": " ".join(x for c in cells for x in c), "rows_ne": sum(1 for c in cells if any(clean(x) for x in c))}))
        block.clear()
    for l in text.split("\n"):
        if l.strip().startswith("|"):
            if not block: start[0] = off
            block.append(l)
        else: flush()
        off += len(l) + 1
    flush(); return out
def html_spans(text):
    low = text.lower(); spans = []; pos = 0
    while True:
        i = low.find("<table", pos)
        if i < 0: return spans
        depth = 0; j = i
        while True:
            a = low.find("<table", j); b = low.find("</table", j)
            if b < 0: j = len(text); break
            if 0 <= a < b: depth += 1; j = a + 6
            else:
                depth -= 1; j = b + 7
                if depth == 0: j = (low.find(">", j) + 1) or len(text); break
        spans.append((i, j)); pos = j
def tables_in(text):
    if text.startswith('{"bench_tables"'):  # 표 전용 기능(행·열·칸 글을 JSON 으로 주는 도구)을 묶은 꼴
        return [{"rows": T["rows"], "cols": T["cols"], "text": " ".join(x for r in T["cells"] for x in r), "rows_ne": sum(1 for r in T["cells"] if any(clean(x) for x in r))} for T in json.loads(text)["bench_tables"]]
    return tables_md_html(text)
def tables_md_html(text):
    # 문서 차례대로: 겉 HTML 표 덩이(표 안 표 포함)는 자리를 남기고 지운 뒤 마크다운 표를 찾고, 둘을 시작 자리 차례로 잇는다
    spans = html_spans(text); items = []; blank = list(text)
    for i, j in spans:
        for k, t in enumerate(html_tables(text[i:j])): items.append((i + k * 1e-6, t))
        for k in range(i, j):
            if blank[k] != "\n": blank[k] = " "
    items += md_tables("".join(blank))
    return [t for _, t in sorted(items, key=lambda x: x[0])]
def key(t): return Counter(re.sub(r"\s|<br>|\*\*|~~|!\[[^\]]*\]\([^)]*\)", "", t))
def sim(a, b):
    if not a and not b: return 1.0
    m = sum((a & b).values()); return m / max(sum(a.values()), sum(b.values()))
def main():
    tools = sys.argv[1:]
    G = {json.loads(l)["id"]: json.loads(l) for l in open("gt/tables_t1.jsonl")}
    docs = [d for d in G.values() if d["tables"]]
    summ = {}
    for tool in tools:
        R = {json.loads(l)["id"]: json.loads(l) for l in open(f"raw/t1_{tool}.jsonl")}
        cnt_all = cnt_top = 0; gt_tables = matched = shape_ok = shape_ok_top = gt_top = 0; gt_data = shape_ok_data = shape_ok_ne = 0; Mh = Bh = 0; any_tables = 0; per = []
        for d in docs:
            r = R.get(d["id"]); txt = ""
            if r and r.get("ok"):
                txt = open(f"out/t1/{tool}/{d['id']}.txt").read()
                if not txt.startswith('{"bench_tables"'): txt = norm(txt)
            tt = tables_in(txt); any_tables += bool(tt)
            gts = d["tables"]; ntop = sum(1 for t in gts if t["depth"] == 0)
            cnt_all += len(tt) == len(gts); cnt_top += len(tt) == ntop
            # 칸 글 재현율(한글 음절)
            gh = Counter(H.findall(" ".join(c["text"] for t in gts for c in t["cells"]))); th = Counter(H.findall(" ".join(t["text"] for t in tt)))
            Mh += sum((gh & th).values()); Bh += sum(gh.values())
            # 짝짓기
            ptr = 0; okd = 0
            keys = [key(t["text"]) for t in tt]
            for g in gts:
                gt_tables += 1; gt_top += g["depth"] == 0; isdata = g["rows"] >= 2 and g["cols"] >= 2; gt_data += isdata
                gk = key(" ".join(c["text"] for c in g["cells"]))
                for j in range(ptr, len(tt)):
                    if sim(gk, keys[j]) >= 0.5:
                        matched += 1; ptr = j + 1
                        if tt[j]["rows"] == g["rows"] and tt[j]["cols"] == g["cols"]:
                            shape_ok += 1; okd += 1; shape_ok_top += g["depth"] == 0; shape_ok_data += isdata
                        gne = len(set(c["r"] for c in g["cells"] if c["text"].strip()))
                        if isdata and tt[j]["rows_ne"] == gne and tt[j]["cols"] == g["cols"]: shape_ok_ne += 1
                        break
            per.append({"id": d["id"], "gt": len(gts), "gt_top": ntop, "tool": len(tt), "shape_ok": okd})
        summ[tool] = {"docs": len(docs), "count_match_all": cnt_all / len(docs), "count_match_top": cnt_top / len(docs), "cell_recall": Mh / Bh if Bh else 0,
                      "gt_tables": gt_tables, "matched": matched, "shape_match": shape_ok / gt_tables, "shape_match_top": shape_ok_top / gt_top, "shape_match_data": shape_ok_data / gt_data, "shape_match_data_nonempty": shape_ok_ne / gt_data, "gt_data": gt_data, "docs_with_any_table": any_tables}
        with open(f"raw/score_t3_{tool}.jsonl", "w") as f:
            for p in per: f.write(json.dumps(p, ensure_ascii=False) + "\n")
    json.dump(summ, open("raw/summary_t3.json", "w"), ensure_ascii=False, indent=1)
    print(f"표 있는 문서 {len(docs)}, 정답 표 {sum(len(d['tables']) for d in docs)}")
    print(f"{'도구':18} {'표수맞음(모두)':>12} {'표수맞음(겉)':>11} {'칸글재현':>8} {'짝지음':>6} {'모양맞음':>8} {'모양(겉)':>8} {'표나온문서':>8} {'자료표모양':>8}")
    for t, s in sorted(summ.items(), key=lambda x: -x[1]["shape_match"]):
        print(f"{t:18} {s['count_match_all']*100:12.1f} {s['count_match_top']*100:11.1f} {s['cell_recall']*100:8.1f} {s['matched']:6} {s['shape_match']*100:8.1f} {s['shape_match_top']*100:8.1f} {s['docs_with_any_table']:8} {s["shape_match_data"]*100:8.1f} {s["shape_match_data_nonempty"]*100:8.1f}")
main()
