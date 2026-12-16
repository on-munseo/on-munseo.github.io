#!/usr/bin/env python3
# 공개 흐름에서는 쓰지 않음 — 처음 표본을 뽑을 때 쓴 대본으로, make_index.py 가 만든 전체 목록(lists/all_hwpx.txt)을 읽는다. 같은 문서로 다시 재려면 ../../make_local_lists.py 를 쓴다.
"""정답(raw/gt)에서 문서마다 특징 수를 세어 lists/features.jsonl 로."""
import json, os, glob, collections
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pairs = {}
for l in open(f'{W}/lists/all_hwpx.txt', encoding='utf-8'):
    if l.startswith('#'): continue
    i, p, pair, corp = l.rstrip('\n').split('\t')
    pairs[i] = (p, pair, corp)
pdfs = set(l.split('\t')[0] for l in open(f'{W}/lists/all_pdf.txt', encoding='utf-8') if not l.startswith('#'))
out = open(f'{W}/lists/features.jsonl', 'w', encoding='utf-8')
agg = collections.Counter()
for f in sorted(glob.glob(f'{W}/raw/gt/*.json')):
    g = json.load(open(f, encoding='utf-8'))
    i = g['id']
    P = [p for p in g['paras'] if p['text'].strip()]
    T = [t for t in g['tables'] if t['ctx'] not in ('hf', 'note')]
    T22 = [t for t in T if t['rows'] >= 2 and t['cols'] >= 2]
    feat = {
        'id': i, 'corp': pairs[i][2], 'pdf_pair': pairs[i][1] in pdfs,
        'paras': len(P),
        'outline': sum(1 for p in P if p['outline']),
        'title_style': sum(1 for p in P if p['title_style']),
        'auto_num': sum(1 for p in P if p['head'] == 'NUMBER'),
        'auto_bullet': sum(1 for p in P if p['head'] == 'BULLET'),
        'typed': sum(1 for p in P if p['typed_marker']),
        'tables': len(T), 'tables22': len(T22),
        'nested': sum(1 for t in T if t['depth'] > 0),
        'merged': sum(1 for t in T22 for c in t['cells'] if c['rs'] > 1 or c['cs'] > 1),
        'header_cells': sum(1 for t in T22 for c in t['cells'] if c['header']),
        'empty_cells': sum(1 for t in T22 for c in t['cells'] if not c['own'].strip() and not c['nested']),
        'footnotes': sum(1 for n in g['notes'] if n['type'] == 'foot'),
        'endnotes': sum(1 for n in g['notes'] if n['type'] == 'end'),
        'headers': sum(1 for h in g['hf'] if h['type'] == 'header' and h['text'].strip()),
        'footers': sum(1 for h in g['hf'] if h['type'] == 'footer' and h['text'].strip()),
        'pagenum': len(g['pagenum']),
        'pics': g['pics'], 'textboxes': sum(1 for t in g['textboxes'] if t.strip()),
        'equations': len(g['equations']), 'multicol': g['multicol'],
    }
    out.write(json.dumps(feat, ensure_ascii=False) + '\n')
    for k, v in feat.items():
        if isinstance(v, bool): agg[k] += v
        elif isinstance(v, int) and v > 0: agg[k + '>0'] += 1; agg[k + '_sum'] += v
print(json.dumps(dict(sorted(agg.items())), ensure_ascii=False, indent=0))
