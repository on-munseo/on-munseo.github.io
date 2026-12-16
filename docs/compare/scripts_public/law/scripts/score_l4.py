"""L4: raw/L1·L2·L3 의 도구 호출 응답 시간(초) 가운데값·95%, 오류(isError·통신 오류)·시간 넘김(60초) 수. 데우기·탐색 호출은 뺀다."""
import json, glob, os, statistics, sys
B = os.path.join(os.path.dirname(__file__), '..')
def pct(v, p):
    v = sorted(v); i = max(0, min(len(v) - 1, int(round(p / 100 * len(v) + 0.5)) - 1)); return v[i]
out = {}
for k in ['on', 'moleg', 'gomdori', 'beopmang']:
    rows = []
    for f in sorted(glob.glob(f'{B}/raw/L[123]_{k}.jsonl')) + sorted(glob.glob(f'{B}/raw/L2cite_{k}.jsonl')) + [f for f in sorted(glob.glob(f'{B}/raw/L2batch_{k}.json'))]:
        rows += [json.load(open(f))] if f.endswith('.json') else [json.loads(l) for l in open(f)]
    sec = [r['sec'] for r in rows if r.get('sec') is not None]
    err = sum(1 for r in rows if r.get('exc') or (r.get('isError') and not (r.get('text') or '').startswith('[HALLUCINATION')))  # chrisryugj 는 틀린 인용을 잡으면 isError 로 돌려주므로 오류로 안 셈
    tout = sum(1 for r in rows if (r.get('sec') or 0) >= 60 or 'timed out' in (r.get('text') or '') + str(r.get('exc', '')))
    loads = [r['load'] for r in rows if 'load' in r]
    out[k] = {'호출': len(rows), '가운데': round(statistics.median(sec), 3) if sec else None, '95%': round(pct(sec, 95), 3) if sec else None,
              '오류': err, '시간넘김': tout, 'load_가운데': round(statistics.median(loads), 2) if loads else None}
    print(k, out[k])
json.dump(out, open(f'{B}/raw/L4_속도.json', 'w'), ensure_ascii=False, indent=1)
