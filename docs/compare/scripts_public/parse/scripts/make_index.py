#!/usr/bin/env python3
# 공개 흐름에서는 쓰지 않음 — 처음 표본을 뽑을 때 쓴 대본으로, 이 저장소에 없는 원래 문서 묶음(manifest.jsonl)을 찾는다. 같은 문서로 다시 재려면 ../../make_local_lists.py 를 쓴다.
"""자료 전체 목록 만들기: lists/all_hwpx.txt·all_hwp.txt·all_pdf.txt (id<TAB>절대경로<TAB>짝 id) — manifest.jsonl 기준, 파일이 있는 것만."""
import json, os, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for base in map(os.path.abspath, sys.argv[1:]):   # 코퍼스 폴더들(저마다 manifest.jsonl 이 있는 곳)
    corp = os.path.basename(base)
    for l in open(f'{base}/manifest.jsonl', encoding='utf-8'):
        d = json.loads(l)
        p = f"{base}/{d['file']}"
        if os.path.exists(p):
            rows.append((corp, d['id'], p, d.get('pair') or '', d.get('fmt') or p.rsplit('.', 1)[-1]))
for fmt in ['hwpx', 'hwp', 'pdf']:
    with open(f'{W}/lists/all_{fmt}.txt', 'w', encoding='utf-8') as f:
        f.write('# id\t경로\t짝id\t자료\n')
        for corp, i, p, pair, fm in sorted(rows, key=lambda r: r[1]):
            if fm == fmt:
                f.write(f'{i}\t{p}\t{pair}\t{corp}\n')
    print(fmt, sum(1 for r in rows if r[4] == fmt))
