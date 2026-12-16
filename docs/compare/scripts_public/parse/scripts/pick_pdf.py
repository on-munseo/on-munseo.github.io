#!/usr/bin/env python3
# 공개 흐름에서는 쓰지 않음 — P7 표본을 처음 고를 때 쓴 대본. 고른 50개는 lists_public/p7_pdf50.jsonl 에 있고, 경로는 ../../make_local_lists.py 가 만든다.
"""P7 표본: 후보(무작위 차례)를 앞에서부터 pdfminer.six 로 글을 꺼내, 한글 음절 300자 이상(글층 있음)인 PDF 50개를 고른다.
pdfminer 글은 고르는 데만 쓴다(정답은 같은 id HWPX 의 XML 글)."""
import os, re, sys, json
from pdfminer.high_level import extract_text
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cands = [l.rstrip('\n').split('\t') for l in open(f'{W}/lists/p7_pdf_candidates.txt', encoding='utf-8') if not l.startswith('#')]
pairs = {}
for l in open(f'{W}/lists/all_pdf.txt', encoding='utf-8'):
    if l.startswith('#'): continue
    i, p, pair, corp = l.rstrip('\n').split('\t'); pairs[i] = pair
picked, log = [], open(f'{W}/raw/p7_pick_log.jsonl', 'w', encoding='utf-8')
for i, p in cands:
    if len(picked) >= 50: break
    try:
        t = extract_text(p, maxpages=60)
        n = len(re.findall(r'[가-힣]', t))
        ok = n >= 300
    except Exception as e:
        n, ok = 0, False
    log.write(json.dumps({'id': i, 'hangul': n, 'picked': ok}, ensure_ascii=False) + '\n')
    if ok: picked.append((i, p))
with open(f'{W}/lists/p7_pdf50.txt', 'w', encoding='utf-8') as f:
    f.write('# P7: 같은 id HWPX 가 있는 PDF 가운데 글층 있는 것(pdfminer 한글 300자 이상) 50개 — 후보 차례는 씨앗 1215 무작위\n')
    for i, p in picked: f.write(f'{i}\t{p}\n')
print(len(picked))
