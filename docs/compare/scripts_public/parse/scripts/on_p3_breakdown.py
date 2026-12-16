#!/usr/bin/env python3
"""On 문서 자료 표 807개를 「같은 자리·첫 줄 뺌·나눔·글로 풂·그밖 밀림·거부 문서」로 나눠 센다 → raw/on_p3_breakdown.json
. 판정은 on_losses.py 와 같다(칸 90% 이상이 같은 자리 / 통째 밀림으로 90% 이상)."""
import json, os, sys, collections
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f'{W}/scripts')
from score_parse import is_data_table, gt_eval_tables, match_tables
from parse_out import load, norm
ids = [l.split('\t')[0] for l in open(f'{W}/lists/p3_tables.txt', encoding='utf-8') if not l.startswith('#') and l.strip()]
C = collections.Counter(); mg_ok = mg_n = 0
for i in ids:
    g = json.load(open(f'{W}/raw/gt/{i}.json', encoding='utf-8')); T = g['tables']; o = load('onmunseo', i)
    keep = gt_eval_tables(g)
    dk = [k for k in keep if is_data_table(T[k])]
    if o is None:
        C['거부 문서'] += len(dk); continue
    m = match_tables([(k, T[k]) for k in keep], o.tables)
    for k in dk:
        t = T[k]; ne = [c for c in t['cells'] if norm(c['own'])]
        if k not in m:
            C['표로 안 냄'] += 1; continue
        at = {(c['r'], c['c']): c for c in o.tables[m[k]]['cells']}
        def okn(dr, dc): return sum(1 for c in ne if (c['r'] + dr, c['c'] + dc) in at and norm(at[(c['r'] + dr, c['c'] + dc)]['own']) == norm(c['own']))
        if okn(0, 0) >= 0.9 * len(ne):
            C['같은 자리'] += 1
            for c in t['cells']:
                if c['rs'] > 1 or c['cs'] > 1:
                    mg_n += 1; oc = at.get((c['r'], c['c']))
                    if oc and oc['rs'] == c['rs'] and oc['cs'] == c['cs']: mg_ok += 1
            continue
        best = max((okn(dr, dc), dr, dc) for dr in range(-3, 4) for dc in range(-2, 3))
        r0 = [c for c in t['cells'] if c['r'] == 0]
        if best[0] >= 0.9 * len(ne):
            C['첫 줄 뺌' if len(r0) == 1 and r0[0]['cs'] == t['cols'] else '그밖 밀림'] += 1
        else:
            C['나눔·일부'] += 1
out = {'자료표': sum(C.values()), '분류': dict(C), '같은자리_합친칸_맞음': mg_ok, '같은자리_합친칸': mg_n}
json.dump(out, open(f'{W}/raw/on_p3_breakdown.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(out)
