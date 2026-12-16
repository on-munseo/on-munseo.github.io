#!/usr/bin/env python3
"""공개 문서 목록(id·url·license)의 문서를 원래 누리집에서 하나씩 내려받는다. 표준 라이브러리만 쓴다.

쓰는 법: python3 fetch_docs.py --lists ../lists_public --docs <받을 폴더> [--only t1_hwpx t1_pdf ...] [--gap 1.0]
- <받을 폴더>/<id>.<hwpx|hwp|pdf|docx|xlsx|pptx> 로 저장한다. 이미 있으면 건너뛴다.
- 「재배포 불가」로 적힌 문서(CX-…)는 기본으로 받지 않는다. 그 기관의 이용 조건을 스스로 확인한 뒤 --with-restricted 로 받는다.
- 기관이 파일을 바꾸거나 내리면 이번 측정과 다른 문서일 수 있다. 받은 파일의 sha256 을 fetched.jsonl 에 적어 둔다.
"""
import argparse, glob, hashlib, json, os, sys, time, urllib.parse, urllib.request
EXT = {'O-docx': 'docx', 'O-xlsx': 'xlsx', 'O-pptx': 'pptx'}
ap = argparse.ArgumentParser(); ap.add_argument('--lists', required=True); ap.add_argument('--docs', required=True)
ap.add_argument('--only', nargs='*'); ap.add_argument('--gap', type=float, default=1.0); ap.add_argument('--with-restricted', action='store_true')
a = ap.parse_args(); os.makedirs(a.docs, exist_ok=True)
rows = {}
for p in sorted(glob.glob(os.path.join(a.lists, '*.jsonl'))):
    n = os.path.basename(p)[:-6]
    if n.startswith('law_') or (a.only and n not in a.only): continue
    for l in open(p, encoding='utf-8'):
        if l.strip(): d = json.loads(l); rows[d['id']] = d
def ext(i, b):
    if i[:6] in EXT: return EXT[i[:6]]
    return 'pdf' if b[:4] == b'%PDF' else 'hwpx' if b[:2] == b'PK' else 'hwp' if b[:4] == bytes.fromhex('d0cf11e0') else None
got = skip = bad = 0
with open(os.path.join(a.docs, 'fetched.jsonl'), 'a', encoding='utf-8') as log:
    for i, d in rows.items():
        if glob.glob(os.path.join(a.docs, glob.escape(i) + '.*')): skip += 1; continue
        if '재배포 불가' in d['license'] and not a.with_restricted: skip += 1; continue
        try:
            u = urllib.parse.quote(d['url'], safe=":/?&=%#+,;@")
            b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (hwp-bench fetch)'}), timeout=120).read()
            e = ext(i, b)
            if not e: raise ValueError('문서가 아닌 응답(%d바이트)' % len(b))
            open(os.path.join(a.docs, f'{i}.{e}'), 'wb').write(b); got += 1
            log.write(json.dumps({'id': i, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}) + '\n'); log.flush()
        except Exception as x: bad += 1; print('못 받음', i, x, file=sys.stderr)
        time.sleep(a.gap)
print(f'받음 {got} · 건너뜀 {skip} · 못 받음 {bad}')
