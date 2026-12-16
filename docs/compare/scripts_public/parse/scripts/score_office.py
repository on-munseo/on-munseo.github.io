#!/usr/bin/env python3
"""P8 오피스 파싱 — 정답은 python-docx·openpyxl·python-pptx 로 꺼낸 글.

쓰임: python -I score_office.py gt      → raw/gt_office/<id>.json
      python -I score_office.py score   → raw/score_P8.jsonl, raw/summary_P8.json
정답:
  docx: 본문 문단 글(비어 있지 않은 것), 제목 문단(스타일 이름 Heading N/제목 N/Title), 표 칸 글(합친 칸은 한 번만)
  xlsx: 모든 시트의 글 칸·정수 칸 값(소수·날짜는 보이는 꼴이 도구마다 달라 뺌)
  pptx: 모든 슬라이드의 글 상자 문단·표 칸 글(그룹 안 포함)
점수: 한글 음절 재현율·정밀도(다중집합), 문단(칸) 나옴 비율(정규화 뒤 앞 20자가 출력에 있나), 표 칸이 표의 칸으로 나온 비율, docx 제목이 # 으로 나온 비율
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = ['onmunseo', 'kordoc', 'treesoop', 'airmang', 'flamingo', 'dayoooun', 'pyhwpx', 'clawhwp', 'jkf87', 'imsebeom', 'jkf87mcp']
NOFEAT = re.compile(r'Unsupported|지원하지 않|not supported|HWP 5\.0\(OLE\) 형식이 아닙니다|^Error:', re.I)


def ids():
    return [l.rstrip('\n').split('\t') for l in open(f'{W}/lists/p8_office.txt', encoding='utf-8') if not l.startswith('#') and l.strip()]


def gt_docx(p):
    import docx
    d = docx.Document(p)
    paras, heads, cells = [], [], []
    for para in d.paragraphs:
        t = para.text.strip()
        if not t: continue
        paras.append(t)
        sn = (para.style.name if para.style is not None else '') or ''
        m = re.match(r'^(Heading|제목)\s*(\d)', sn)
        if m or sn == 'Title':
            heads.append({'text': t, 'level': int(m.group(2)) if m else 0})
    for tb in d.tables:
        seen = set()
        for row in tb.rows:
            for c in row.cells:
                if id(c._tc) in seen: continue
                seen.add(id(c._tc))
                t = c.text.strip()
                if t: cells.append(t)
    return {'paras': paras, 'heads': heads, 'cells': cells}


def gt_xlsx(p):
    import openpyxl
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    cells = []
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            for v in row:
                if v is None: continue
                if isinstance(v, bool): continue
                if isinstance(v, int): cells.append(str(v))
                elif isinstance(v, str) and v.strip(): cells.append(v.strip())
    return {'paras': [], 'heads': [], 'cells': cells, 'sheets': len(wb.worksheets)}


def gt_pptx(p):
    from pptx import Presentation
    pr = Presentation(p)
    paras, cells = [], []
    def walk(shapes):
        for sh in shapes:
            if sh.shape_type == 6 and hasattr(sh, 'shapes'):  # 그룹
                walk(sh.shapes)
            if getattr(sh, 'has_text_frame', False) and sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    t = ''.join(r.text for r in para.runs).strip()
                    if t: paras.append(t)
            if getattr(sh, 'has_table', False) and sh.has_table:
                for row in sh.table.rows:
                    for c in row.cells:
                        if c.is_spanned: continue
                        t = c.text.strip()
                        if t: cells.append(t)
    for s in pr.slides:
        walk(s.shapes)
    return {'paras': paras, 'heads': [], 'cells': cells, 'slides': len(pr.slides)}


def make_gt():
    os.makedirs(f'{W}/raw/gt_office', exist_ok=True)
    for i, p in ids():
        fmt = p.rsplit('.', 1)[-1]
        try:
            g = {'docx': gt_docx, 'xlsx': gt_xlsx, 'pptx': gt_pptx}[fmt](p)
            g['id'] = i; g['fmt'] = fmt
            json.dump(g, open(f'{W}/raw/gt_office/{i}.json', 'w', encoding='utf-8'), ensure_ascii=False)
        except Exception as e:
            print('정답 실패', i, e)
    print('정답 만듦')


def score():
    from parse_out import load, norm
    hang = lambda s: re.findall(r'[가-힣]', s or '')
    runlog = {}
    for t in TOOLS:
        p = f'{W}/raw/run_office_{t}.jsonl'
        if os.path.exists(p):
            for l in open(p, encoding='utf-8'):
                d = json.loads(l)
                if 'id' in d: runlog[(t, d['id'])] = d
    out = open(f'{W}/raw/score_P8.jsonl', 'w', encoding='utf-8')
    agg = collections.defaultdict(collections.Counter)
    for i, p in ids():
        g = json.load(open(f'{W}/raw/gt_office/{i}.json', encoding='utf-8'))
        fmt = g['fmt']
        gtext = g['paras'] + g['cells']
        gc = collections.Counter(h for x in gtext for h in hang(x))
        for t in TOOLS:
            rl = runlog.get((t, i), {})
            o = load(t, i)
            rec = {'tool': t, 'id': i, 'fmt': fmt}
            A = agg[(t, fmt)]
            if o is None or not rl.get('ok') or (len(o.raw) < 400 and NOFEAT.search(o.raw.strip())):
                rec['nofeat'] = True; rec['err'] = (rl.get('err') or (o.raw[:150] if o else '결과 없음'))[:200]
                out.write(json.dumps(rec, ensure_ascii=False) + '\n'); A['nofeat'] += 1; continue
            s = norm(o.text)
            oc = collections.Counter(hang(o.text))
            rec['gt_syl'] = sum(gc.values()); rec['inter'] = sum((gc & oc).values()); rec['out_syl'] = sum(oc.values())
            rec['units'] = len(gtext)
            if fmt == 'xlsx':
                # 엑셀은 칸이 수만 개라 글 찾기 대신: 칸 글이 출력의 표 칸이나 한 줄(정규화)과 같은지
                bag = collections.Counter(norm(c['own']) for T in o.tables for c in T['cells'])
                bag.update(norm(l) for l in o.text.split('\n'))
                rec['units_ok'] = 0
                for x in gtext:
                    k = norm(x)
                    if k and (bag[k] > 0 or (len(k) >= 6 and k[:20] in s)):
                        rec['units_ok'] += 1
            else:
                rec['units_ok'] = sum(1 for x in gtext if norm(x) and norm(x)[:20] in s)
            rec['units_nonempty'] = sum(1 for x in gtext if norm(x))
            allc = collections.Counter(norm(c['own']) for T in o.tables for c in T['cells'] if norm(c['own']))
            rec['cells'] = sum(1 for c in g['cells'] if norm(c)); rec['cells_ok'] = 0
            for c in g['cells']:
                k = norm(c)
                if k and allc[k] > 0: allc[k] -= 1; rec['cells_ok'] += 1
            oh = [norm(x) for _, x in o.heads]
            rec['heads'] = len(g['heads']); rec['heads_ok'] = sum(1 for h in g['heads'] if norm(h['text']) in oh)
            rec['empty'] = len(s) < 20
            out.write(json.dumps(rec, ensure_ascii=False) + '\n')
            A['docs'] += 1
            A['m_syl'] += rec['inter'] / rec['gt_syl'] if rec['gt_syl'] else 1
            if rec['cells']:
                A['m_cells'] += rec['cells_ok'] / rec['cells']
            for k in ('gt_syl', 'inter', 'out_syl', 'units_nonempty', 'units_ok', 'cells', 'cells_ok', 'heads', 'heads_ok', 'empty'):
                A[k] += rec[k]
    summ = {}
    pc = lambda a, b: round(100 * a / b, 1) if b else None
    # 문서 평균(실패=0): 형식마다 20개 전부를 분모로
    ndocs = collections.Counter(p.rsplit('.', 1)[-1] for _, p in ids())
    ntab = collections.Counter()
    for i, p in ids():
        g = json.load(open(f'{W}/raw/gt_office/{i}.json', encoding='utf-8'))
        if any(norm(c) for c in g['cells']): ntab[g['fmt']] += 1
    for (t, fmt), A in sorted(agg.items()):
        if A['docs'] == 0:
            summ.setdefault(t, {})[fmt] = {'기능': '없음(또는 실패)', '실패': A['nofeat']}
            continue
        summ.setdefault(t, {})[fmt] = {'문서': A['docs'], '실패·기능없음': A['nofeat'], '빈결과': A['empty'],
            '문서평균_음절재현율(실패=0)': pc(A['m_syl'], ndocs[fmt]), '문서평균_표칸(실패=0)': pc(A['m_cells'], ntab[fmt]),
            '음절_재현율': pc(A['inter'], A['gt_syl']), '음절_정밀도': pc(A['inter'], A['out_syl']),
            '문단칸_나옴': pc(A['units_ok'], A['units_nonempty']), '표칸이_표로': pc(A['cells_ok'], A['cells']), '표칸수': A['cells'],
            '제목_#': pc(A['heads_ok'], A['heads']), '제목수': A['heads']}
    json.dump(summ, open(f'{W}/raw/summary_P8.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for t in TOOLS:
        if t in summ:
            for fmt, v in summ[t].items():
                print(f'{t:9s} {fmt}', json.dumps(v, ensure_ascii=False))


if __name__ == '__main__':
    {'gt': make_gt, 'score': score}[sys.argv[1]]()
