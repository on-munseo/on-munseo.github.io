# 속도 요약: raw/t{1,2}s_<도구>_speed.jsonl → raw/summary_speed.json {"section": 마크다운}
import json, glob, os, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from names import NAMES
def q(v, p):
    v = sorted(v); return v[min(len(v)-1, int(round(p*(len(v)-1))))]
rows = {}
for f in sorted(glob.glob("raw/t[12]s_*_speed.jsonl")):
    task = os.path.basename(f)[:2]; tool = os.path.basename(f)[4:-len("_speed.jsonl")]
    R = [json.loads(l) for l in open(f) if l.strip()]
    ok = [r["ms"] for r in R if r.get("ok") and not r.get("isError") and r.get("len", 1) > 0]
    loads = [float(r["load"]) for r in R if r.get("load")]
    rows.setdefault(tool, {})[task] = dict(n=len(R), ok=len(ok), med=statistics.median(ok) if ok else None, p95=q(ok, .95) if ok else None,
        lmin=min(loads) if loads else None, lmax=max(loads) if loads else None)
SUM = {k: json.load(open(f"raw/summary_{k}.json"))["tools"] for k in ("t1", "t2")}
def c(d, tool=None, task=None):
    if not d: return "— (HWPX 못 읽음 · 안 잼)" if tool == "jkf87hwp" else "안 잼"
    if tool and SUM[task].get(tool, {}).get("f1", 1) < 0.05: return f"— (못 읽음 · {d['n']}개)"
    if not d["ok"]: return f"— (성공 0/{d['n']})"
    return f"{d['med']:.0f} / {d['p95']:.0f} ms ({d['ok']}/{d['n']})"
def ld(d): return f"{d['lmin']:.1f}–{d['lmax']:.1f}" if d and d["lmin"] is not None else "-"
L = ["| 도구 | T1 HWPX 가운데값 / 95% (성공 수) | T1 부하 | T2 HWP 가운데값 / 95% (성공 수) | T2 부하 |", "|---|---|---|---|---|"]
for t in sorted(rows, key=lambda t: (rows[t].get("t1") or {}).get("med") or 1e9):
    a, b = rows[t].get("t1"), rows[t].get("t2")
    L.append(f"| {NAMES.get(t, t)} | {c(a, t, 't1')} | {ld(a)} | {c(b, t, 't2')} | {ld(b)} |")
sec = "도구 하나씩, 데우기 1번 뒤. 시간은 성공한 문서만. 부하 = 재는 동안 1분 load average 최소–최대.\n\n" + "\n".join(L)
json.dump({"section": sec, "rows": rows}, open("raw/summary_speed.json", "w"), ensure_ascii=False, indent=1)
print(sec)
