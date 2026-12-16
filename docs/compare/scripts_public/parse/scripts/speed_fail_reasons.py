#!/usr/bin/env python3
"""속도 측정의 실패(오류·빈 결과·시간 넘김)를 도구·목록·까닭별로 묶는다 → raw/speed_fail_reasons.md
쓰임: python speed_fail_reasons.py r1 r2 r3
"""
import json, os, re, sys, collections
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f'{W}/scripts')
from summarize_speed_lib import empty_out  # noqa
from make_tables import NAMES, ORDER

Rs = sys.argv[1:] or ['r1']


def reason(d, t):
    if d.get('timeout'):
        return '시간 넘김(60초)'
    if d['ok']:
        s = open(f'{W}/raw/out/{t}/{d["id"]}.txt', encoding='utf-8', errors='replace').read().strip()
        s = re.sub(r'\s+', ' ', s)
        if re.search(r'<body>\s*</body>', s): return '빈 결과: 본문 없는 HTML'
        if not s: return '빈 결과: 빈 글'
        return '빈 결과: ' + s[:70]
    e = d['err'].replace('\n', ' ')
    e = re.sub(r'\(\d+×\d+', '(…', e)
    if 'ZipFile' in e or 'zipfile' in e: return '오류: 파이썬 ZipFile 오류(ZIP 이 아님)'
    if 'CFB' in e: return '오류: CFB 열기 실패'
    return '오류: ' + re.sub(r'^RuntimeError: (도구 오류: )?', '', e)[:90]


rows = collections.OrderedDict()
for t in ORDER:
    for L in ('hwpx300', 'hwp_all'):
        for R in Rs:
            p = f'{W}/raw/run_sp{R}_{L}_{t}.jsonl'
            if not os.path.exists(p): continue
            for l in open(p, encoding='utf-8'):
                d = json.loads(l)
                if 'summary' in d: continue
                if d['ok'] and not empty_out(t, d['id']): continue
                k = (t, L, reason(d, t))
                rows.setdefault(k, {'회차': collections.Counter(), 'ids': set()})
                rows[k]['회차'][R] += 1
                rows[k]['ids'].add(d['id'])
out = ['| 도구 | 문서 | 까닭 | 회차별 수 | 문서 id(최대 4개) |', '|---|---|---|---|---|']
for (t, L, why), v in rows.items():
    cnt = ' / '.join(str(v['회차'].get(R, 0)) for R in Rs)
    ids = sorted(v['ids'])
    more = f' 외 {len(ids) - 4}개' if len(ids) > 4 else ''
    out.append(f"| {NAMES[t]} | {'HWPX' if L == 'hwpx300' else 'HWP'} | {why.replace('|', '/')} | {cnt} | {', '.join(ids[:4])}{more} |")
open(f'{W}/raw/speed_fail_reasons.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out))
