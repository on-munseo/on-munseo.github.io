#!/usr/bin/env python3
"""속도·메모리 요약: raw/run_sp<회차>_{hwpx300,hwp_all}_<도구>.jsonl → raw/summary_speed_<회차>.json, 화면 표.
- 시간: 데우기 1번 뒤 문서마다 잰 값(초). 가운데·95%는 성공(빈 결과 아님) 문서만, 합계는 시도한 문서 전부.
- 실패: 도구 오류·멈춤, 빈 결과(안내 줄·태그를 뗀 뒤 한글·영문·숫자 20자 미만이거나 「지원 안 함·Error」 글), 시간 넘김(60초).
- 메모리: 도구 프로세스(자식 전부) RSS 의 가장 큰 값(10ms 표본 + 끝난 자식 ru_maxrss 중 큰 것).
쓰임: python summarize_speed.py r1
"""
import json, os, re, sys, statistics
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = sys.argv[1] if len(sys.argv) > 1 else 'r1'
TOOLS = ['onmunseo', 'kordoc', 'treesoop', 'airmang', 'flamingo', 'dayoooun', 'pyhwpx', 'clawhwp', 'jkf87', 'imsebeom', 'jkf87mcp']
sys.path.insert(0, f'{W}/scripts')
from summarize_speed_lib import empty_out, BAD  # noqa


def pct(xs, q):
    if not xs: return None
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    f = int(k); c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


out = {}
for t in TOOLS:
    for L in ('hwpx300', 'hwp_all'):
        p = f'{W}/raw/run_sp{R}_{L}_{t}.jsonl'
        if not os.path.exists(p):
            continue
        recs, summ = [], {}
        for l in open(p, encoding='utf-8'):
            d = json.loads(l)
            if 'summary' in d: summ = d['summary']
            else: recs.append(d)
        ok = [d for d in recs if d['ok'] and not empty_out(t, d['id'])]
        empty = [d for d in recs if d['ok'] and empty_out(t, d['id'])]
        fail = [d for d in recs if not d['ok'] and not d.get('timeout')]
        to = [d for d in recs if d.get('timeout')]
        secs = [d['sec'] for d in ok]
        rss = max([d.get('rss_mb', 0) for d in recs] + [summ.get('peak_rss_mb_all', 0), summ.get('children_maxrss_mb', 0)])
        out.setdefault(t, {})[L] = {
            '문서': len(recs), '성공': len(ok), '빈결과': len(empty), '오류': len(fail), '시간넘김': len(to),
            '가운데_초': round(statistics.median(secs), 4) if secs else None,
            '95%_초': round(pct(secs, 0.95), 4) if secs else None,
            '합계_초(시도 전부)': round(sum(d['sec'] for d in recs), 2),
            '합계_초(성공만)': round(sum(secs), 2),
            '최대RSS_MB': round(rss, 1),
            '서버시작_초': summ.get('start_sec'), '다시띄움': summ.get('restarts'),
            'load_전': [round(x, 2) for x in summ.get('load_before', [])], 'load_후': [round(x, 2) for x in summ.get('load_after', [])],
            '잰때': summ.get('when'),
            '오류_예': (fail[0]['err'][:120] if fail else (empty[0]['id'] + ' 빈 결과' if empty else '')),
        }
json.dump(out, open(f'{W}/raw/summary_speed_{R}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for t, v in out.items():
    for L, s in v.items():
        print(f'{t:9s} {L:8s}', json.dumps({k: s[k] for k in ('성공', '빈결과', '오류', '시간넘김', '가운데_초', '95%_초', '합계_초(시도 전부)', '최대RSS_MB', 'load_전')}, ensure_ascii=False))
