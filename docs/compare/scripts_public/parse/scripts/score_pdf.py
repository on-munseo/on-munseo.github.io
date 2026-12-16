#!/usr/bin/env python3
"""P7 PDF 파싱 채점 — 정답은 같은 id 의 HWPX 를 XML 로 직접 읽은 글(raw/gt/<짝 id>.json; 머리말·꼬리말 뺌, 각주 넣음).

점수: 한글 음절 재현율·정밀도·F1(다중집합), 한글 음절 이음(2글자) 재현율(차례 반영),
      표 칸 재현율(정답 2x2 이상 표의 글 있는 칸이 도구 출력 표의 칸으로 나오나), 쪽 번호 줄(「- 3 -」 꼴) 남은 문서 수.
쓰임: python score_pdf.py → raw/score_P7.jsonl, 화면에 도구별 합계
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_out import load, norm
from score_parse import is_data_table

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = ['onmunseo', 'kordoc', 'treesoop', 'airmang', 'flamingo', 'dayoooun', 'pyhwpx', 'clawhwp', 'jkf87', 'imsebeom']
PAGE = re.compile(r'^\s*[-–—]\s*\d{1,3}\s*[-–—]\s*$')
NOFEAT = re.compile(r'Unsupported file extension|지원하지 않는 형식|not supported', re.I)

pair = {}
for l in open(f'{W}/lists/all_pdf.txt', encoding='utf-8'):
    if l.startswith('#'): continue
    i, p, pr, corp = l.rstrip('\n').split('\t'); pair[i] = pr
ids = [l.split('\t')[0] for l in open(f'{W}/lists/p7_pdf50.txt', encoding='utf-8') if not l.startswith('#') and l.strip()]


def hang(s):
    return re.findall(r'[가-힣]', s)


def bigrams(lines):
    c = collections.Counter()
    for l in lines:
        h = ''.join(hang(l))
        for k in range(len(h) - 1):
            c[h[k:k + 2]] += 1
    return c


runlog = {}
for t in TOOLS:
    p = f'{W}/raw/run_pdf_{t}.jsonl'
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            d = json.loads(l)
            if 'id' in d: runlog[(t, d['id'])] = d

out = open(f'{W}/raw/score_P7.jsonl', 'w', encoding='utf-8')
agg = collections.defaultdict(collections.Counter)
for i in ids:
    g = json.load(open(f'{W}/raw/gt/{pair[i]}.json', encoding='utf-8'))
    gl = [t for ctx, t in g['seq']] + [n['text'] for n in g['notes']]
    gc = collections.Counter(h for l in gl for h in hang(l))
    gb = bigrams(gl)
    cells = [c for t in g['tables'] if t['ctx'] not in ('hf', 'note') and t['rows'] >= 2 and t['cols'] >= 2 for c in t['cells'] if norm(c['own'])]
    dcells = [c for t in g['tables'] if t['ctx'] not in ('hf', 'note') and is_data_table(t) for c in t['cells'] if norm(c['own'])]
    for t in TOOLS:
        rl = runlog.get((t, i), {})
        o = load(t, i)
        rec = {'tool': t, 'id': i, 'hwpx': pair[i]}
        if o is None or not rl.get('ok', False) or (len(o.raw) < 300 and NOFEAT.search(o.raw)):
            rec['nofeat'] = True
            rec['err'] = (rl.get('err') or (o.raw[:120] if o else '결과 없음'))[:200]
            out.write(json.dumps(rec, ensure_ascii=False) + '\n')
            agg[t]['nofeat'] += 1
            continue
        oc = collections.Counter(hang(o.text))
        inter = sum((gc & oc).values())
        rec['gt_syl'] = sum(gc.values()); rec['out_syl'] = sum(oc.values()); rec['inter'] = inter
        ob = bigrams(o.text.split('\n'))
        rec['gt_bi'] = sum(gb.values()); rec['bi_inter'] = sum((gb & ob).values())
        allc = collections.Counter(norm(c['own']) for T in o.tables for c in T['cells'] if norm(c['own']))
        a2 = allc.copy()
        rec['cells'] = len(cells); rec['cells_ok'] = 0
        for c in cells:
            k = norm(c['own'])
            if allc[k] > 0: allc[k] -= 1; rec['cells_ok'] += 1
        rec['dcells'] = len(dcells); rec['dcells_ok'] = 0
        for c in dcells:
            k = norm(c['own'])
            if a2[k] > 0: a2[k] -= 1; rec['dcells_ok'] += 1
        rec['tables_out'] = len(o.tables)
        rec['page_lines'] = sum(1 for l in o.raw.split('\n') if PAGE.match(l))
        rec['empty'] = rec['out_syl'] < 50
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        A = agg[t]
        for k in ('gt_syl', 'out_syl', 'inter', 'gt_bi', 'bi_inter', 'cells', 'cells_ok', 'dcells', 'dcells_ok'):
            A[k] += rec[k]
        A['docs'] += 1; A['page_leak_docs'] += int(rec['page_lines'] > 0); A['empty'] += int(rec['empty'])
        # 문서별 재현율 모음(가운데 값용)
        A.setdefault('_r', [])
summ = {}
for t in TOOLS:
    A = agg[t]
    if A['docs'] == 0:
        summ[t] = {'기능': '없음', '실패': A['nofeat']}
        continue
    R = A['inter'] / A['gt_syl']; P = A['inter'] / A['out_syl'] if A['out_syl'] else 0
    summ[t] = {'문서': A['docs'], '기능없음_실패': A['nofeat'], '음절_재현율': round(100 * R, 1), '음절_정밀도': round(100 * P, 1),
               '음절_F1': round(200 * R * P / (R + P), 1) if R + P else 0, '이음_재현율': round(100 * A['bi_inter'] / A['gt_bi'], 1),
               '표칸_재현율': round(100 * A['cells_ok'] / A['cells'], 1) if A['cells'] else None, '표칸': A['cells'],
               '자료표칸_재현율': round(100 * A['dcells_ok'] / A['dcells'], 1) if A['dcells'] else None,
               '쪽번호줄_남은문서': A['page_leak_docs'], '빈결과': A['empty']}
json.dump(summ, open(f'{W}/raw/summary_P7.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for t, v in summ.items():
    print(f'{t:10s}', json.dumps(v, ensure_ascii=False))
