#!/usr/bin/env python3
"""P1~P6 채점 — 정답(raw/gt/<id>.json, XML 직접 읽기)과 도구 출력(raw/out/<tool>/<id>.txt)을 비교.

쓰임: python score_parse.py [도구들 쉼표]  → raw/score_P*.jsonl (도구×문서), raw/score_parse_summary.json
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_out import load, norm, hangul

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = ['onmunseo', 'kordoc', 'treesoop', 'airmang', 'flamingo', 'dayoooun', 'pyhwpx', 'clawhwp', 'jkf87', 'imsebeom']
if len(sys.argv) > 1:
    TOOLS = sys.argv[1].split(',')


def ids_of(name):
    return [l.split('\t')[0] for l in open(f'{W}/lists/{name}.txt', encoding='utf-8') if not l.startswith('#') and l.strip()]


GT = {}
def gt(i):
    if i not in GT:
        GT[i] = json.load(open(f'{W}/raw/gt/{i}.json', encoding='utf-8'))
    return GT[i]


def lis_len(seq):
    import bisect
    tails = []
    for x in seq:
        k = bisect.bisect_left(tails, x)
        if k == len(tails): tails.append(x)
        else: tails[k] = x
    return len(tails)


class NormIndex:
    """출력 글을 정규화한 긴 문자열과, 그 안 위치 → 줄 번호."""
    def __init__(self, o):
        self.o = o
        self.lines = o.text.split('\n')
        buf = []; self.pos2line = []
        for li, l in enumerate(self.lines):
            n = norm(l)
            buf.append(n)
            self.pos2line.extend([li] * len(n))
        self.s = ''.join(buf)

    def find(self, key, start=0):
        return self.s.find(key, start) if key else -1

    def line_of(self, pos):
        return self.pos2line[pos] if 0 <= pos < len(self.pos2line) else -1


def key_of(text, n=24):
    k = norm(text)
    return k[:n]


# ---------------- P1 제목 단계 ----------------
CAPTION_STYLE = re.compile(r'(표|그림|도표|캡션|사진|Caption)')
def gt_headings(g):
    hs = []
    for p in g['paras']:
        t = p['text'].strip()
        if not t or not norm(t):
            continue
        lv = None
        if p['outline']:
            lv = p['outline']; src = '개요'
        elif p['title_style'] and not CAPTION_STYLE.search(p['style']):
            st = p['style']
            if re.search(r'\d', st) and re.search(r'(제목|Heading)\s*\d', st):
                lv = int(re.search(r'(\d+)', re.search(r'(제목|Heading)\s*\d+', st).group(0)).group(1))
            elif '큰' in st or '양식' in st or 'Title' in st or '알림' in st:
                lv = 1
            elif '중' in st:
                lv = 2
            elif '소' in st:
                lv = 3
            else:
                lv = 2
            src = '제목모양'
        if lv:
            hs.append({'text': t, 'level': lv, 'src': src})
    return hs


def score_p1(tool, i, o, g):
    H = gt_headings(g)
    if not H:
        return None
    th = [(lv, norm(t)) for lv, t in o.heads] if o else []
    found = []
    used = set()
    for h in H:
        k = norm(h['text'])
        hit = None
        for j, (lv, tn) in enumerate(th):
            if j in used or not tn:
                continue
            if tn == k or (len(k) >= 4 and (k in tn or tn in k) and min(len(k), len(tn)) / max(len(k), len(tn)) >= 0.6):
                hit = j; break
        if hit is not None:
            used.add(hit)
        found.append(hit)
    n_found = sum(1 for x in found if x is not None)
    # 단계: 연이은 정답 제목 쌍(둘 다 제목으로 나온 것)에서 깊어짐·같음·얕아짐이 같은지
    pairs = ok = 0
    prev = None
    for h, hit in zip(H, found):
        if hit is None:
            continue
        if prev is not None:
            gd = (h['level'] > prev[0]) - (h['level'] < prev[0])
            td = (th[hit][0] > prev[1]) - (th[hit][0] < prev[1])
            pairs += 1; ok += (gd == td)
        prev = (h['level'], th[hit][0])
    r = {'n_gt': len(H), 'found': n_found, 'tool_heads': len(th), 'tool_heads_match': len(used),
         'pairs': pairs, 'pairs_ok': ok, 'gt_levels': sorted(set(h['level'] for h in H))}
    for src, tag in (('개요', 'ol'), ('제목모양', 'ts')):
        r['n_' + tag] = sum(1 for h in H if h['src'] == src)
        r['found_' + tag] = sum(1 for h, x in zip(H, found) if h['src'] == src and x is not None)
    # 개요 문단만으로 본 단계 맞음
    pairs2 = ok2 = 0; prev = None
    for h, hit in zip(H, found):
        if h['src'] != '개요' or hit is None:
            continue
        if prev is not None:
            gd = (h['level'] > prev[0]) - (h['level'] < prev[0]); td = (th[hit][0] > prev[1]) - (th[hit][0] < prev[1])
            pairs2 += 1; ok2 += (gd == td)
        prev = (h['level'], th[hit][0])
    r['pairs_ol'] = pairs2; r['pairs_ok_ol'] = ok2
    return r


# ---------------- P2 글머리 단계 ----------------
MD_LIST = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+')
def score_p2(tool, i, o, g, idx):
    items = []
    for p in g['paras']:
        t = p['text'].strip()
        if not t or not norm(t):
            continue
        if p['outline'] or p['title_style']:
            continue
        if p['head'] in ('BULLET', 'NUMBER') and p['auto_marker'] is not None:
            items.append({'kind': 'auto', 'marker': p['auto_marker'], 'text': t, 'level': p['level']})
        elif p['typed_marker']:
            items.append({'kind': 'typed', 'marker': p['typed_marker'], 'text': t[1:].strip() or t, 'level': None})
    if not items:
        return None
    res = {'n_typed': 0, 'n_auto': 0, 'found_typed': 0, 'found_auto': 0, 'marker_typed': 0, 'marker_auto': 0, 'marker_auto_any': 0,
           'order_n': 0, 'order_lis': 0}
    positions = []
    last = 0
    for it in items:
        res['n_' + it['kind']] += 1
        k = key_of(it['text'], 16)
        if len(k) < 4:
            continue
        pos = idx.find(k, last) if o else -1
        if pos < 0 and o:
            pos = idx.find(k)
        if pos < 0:
            continue
        last = pos
        res['found_' + it['kind']] += 1
        positions.append(pos)
        li = idx.line_of(pos)
        line = o.lines_text[li] if li >= 0 else ''
        # 줄에서 항목 글이 시작하기 전 부분(표지 자리)
        head = line.lstrip()
        if it['kind'] == 'typed':
            mk = it['marker']
            pre = head[:6].replace('\\', '')
            if mk in pre or (mk in '-–—' and re.match(r'^[-–—]', pre)) or (mk in '·∙ㆍ•' and re.search(r'[·∙ㆍ•]', pre)):
                res['marker_typed'] += 1
        else:
            mk = (it['marker'] or '').replace('^', '').strip()
            pua = bool(mk) and all(0xE000 <= ord(ch) <= 0xF8FF or 0xF0000 <= ord(ch) for ch in mk)
            pre = head[:12].replace('\\', '')
            kk = it['text'].strip()[:2]
            j = pre.find(kk) if kk else -1
            prefix = pre[:j] if j > 0 else ''
            if pua:
                # 기호 글꼴(사용자 영역) 글머리: 어떤 글머리 기호든 나오면 맞음으로 봄
                if prefix.strip() and not norm(prefix) or re.match(r'^\s*[-*+•·●○◦▪■□◆◇❍➢▶►]', line):
                    res['marker_auto'] += 1
            elif mk and (mk in pre[:len(mk) + 4] or norm(mk) and norm(mk) == norm(prefix)):
                res['marker_auto'] += 1
            if prefix.strip() or MD_LIST.match(line):
                res['marker_auto_any'] += 1
    res['order_n'] = len(positions)
    res['order_lis'] = lis_len(positions)
    return res


# ---------------- P3 표 세부 ----------------
def gt_eval_tables(g):
    T = g['tables']
    keep = [k for k, t in enumerate(T) if t['ctx'] not in ('hf', 'note') and t['rows'] >= 2 and t['cols'] >= 2]
    return keep


def tbl_textset(cells, key='own'):
    return collections.Counter(norm(c[key]) for c in cells if norm(c[key]))


def match_tables(gtabs, otabs):
    """정답 표 ↔ 도구 표: 칸 글 겹침(다중집합 자카드)이 큰 차례로 1:1."""
    cand = []
    for a, gtb in gtabs:
        ga = tbl_textset(gtb['cells'])
        if not ga:
            continue
        for b, otb in enumerate(otabs):
            ob = tbl_textset(otb['cells'])
            if not ob:
                continue
            inter = sum((ga & ob).values()); uni = sum((ga | ob).values())
            j = inter / uni if uni else 0
            if j >= 0.3:
                cand.append((j, a, b))
    cand.sort(reverse=True)
    ma, mb, m = set(), set(), {}
    for j, a, b in cand:
        if a in ma or b in mb:
            continue
        ma.add(a); mb.add(b); m[a] = b
    return m


def is_data_table(t):
    """자료 표: 2x2 이상이고, 글 있는 칸이 4개 이상이며 칸(시작 칸 기준)의 40% 이상에 글이 있음 — 꾸밈 틀 표와 가르기 위한 객관 기준."""
    ne = sum(1 for c in t['cells'] if norm(c['own']))
    return t['rows'] >= 2 and t['cols'] >= 2 and ne >= 4 and ne >= 0.4 * max(1, len(t['cells']))


def p3_table_stats(r, pre, gtb, otb):
    cells = gtb['cells']
    ne = [c for c in cells if norm(c['own'])]
    mg = [c for c in cells if c['rs'] > 1 or c['cs'] > 1]
    em = [c for c in cells if not norm(c['own']) and not c['nested']]
    hd = [c for c in cells if c['header']]
    r[pre + 'n_tables'] += 1
    r[pre + 'cells'] += len(ne); r[pre + 'merged'] += len(mg); r[pre + 'empty'] += len(em); r[pre + 'header'] += len(hd)
    if otb is None:
        return
    r[pre + 'found'] += 1
    r[pre + 'shape_ok'] += int(otb['rows'] == gtb['rows'] and otb['cols'] == gtb['cols'])
    at = {(c['r'], c['c']): c for c in otb['cells']}
    for c in ne:
        oc = at.get((c['r'], c['c']))
        if oc is not None and norm(oc['own']) == norm(c['own']):
            r[pre + 'cells_ok'] += 1
    # 줄·칸이 통째로 밀린 경우(예: 맨 윗줄 「단위」를 표 밖으로 뺌): 가장 잘 맞는 밀림 하나를 골라 셈
    best = 0
    for dr in range(-3, 4):
        for dc in range(-2, 3):
            n_ok = 0
            for c in ne:
                oc = at.get((c['r'] + dr, c['c'] + dc))
                if oc is not None and norm(oc['own']) == norm(c['own']):
                    n_ok += 1
            best = max(best, n_ok)
    r[pre + 'cells_shift_ok'] += best
    for c in mg:
        oc = at.get((c['r'], c['c']))
        if oc is not None and oc['rs'] == c['rs'] and oc['cs'] == c['cs']:
            r[pre + 'merged_ok'] += 1
    for c in em:
        oc = at.get((c['r'], c['c']))
        if oc is not None and not norm(oc['own']) and not oc['nested']:
            r[pre + 'empty_ok'] += 1
    for c in hd:
        oc = at.get((c['r'], c['c']))
        if oc is not None and oc.get('th'):
            r[pre + 'header_ok'] += 1


def score_p3(tool, i, o, g):
    keep = gt_eval_tables(g)
    if not keep:
        return None
    T = g['tables']
    otabs = o.tables if o else []
    m = match_tables([(k, T[k]) for k in keep], otabs)
    r = collections.Counter()
    out22 = sum(1 for t in otabs if t['rows'] >= 2 and t['cols'] >= 2)
    r['count_equal'] = int(out22 == len(keep))
    for k in keep:
        otb = otabs[m[k]] if k in m else None
        p3_table_stats(r, '', T[k], otb)
        if is_data_table(T[k]):
            p3_table_stats(r, 'd_', T[k], otb)
    # 칸 글(위치 무관): 정답 칸 글이 도구 출력 어느 표의 칸 글로든 있나
    allc = collections.Counter(norm(c['own']) for t in otabs for c in t['cells'] if norm(c['own']))
    for k in keep:
        for c in T[k]['cells']:
            n_ = norm(c['own'])
            if n_ and allc[n_] > 0:
                allc[n_] -= 1; r['cells_any_ok'] += 1
                if is_data_table(T[k]): r['d_cells_any_ok'] += 1
    # 표 안의 표: 정답 안쪽 표(글 있는 것)가 도구 출력에서도 표로 나오나, 어느 표의 칸 안에 들어 있나
    nested = [k for k, t in enumerate(T) if t['depth'] > 0 and t['ctx'] not in ('hf', 'note') and tbl_textset(t['cells'])]
    if nested:
        mn = match_tables([(k, T[k]) for k in nested], otabs)
        r['nested_n'] = len(nested)
        r['nested_found'] = len(mn)
        r['nested_inplace'] = sum(1 for k in mn if otabs[mn[k]]['parent'] is not None)
    return dict(r)


# ---------------- P4 각주·머리말·쪽 번호 ----------------
PAGE_LINE = re.compile(r'^\s*[-–—]\s*\d{1,3}\s*[-–—]\s*$|^\s*\d{1,3}\s*/\s*\d{1,3}\s*$|^\s*page\s*\d+\s*$', re.I)
def score_p4(tool, i, o, g, idx):
    r = collections.Counter()
    for n in g['notes']:
        nt = norm(n['text'])
        if len(nt) < 4:
            continue
        r['notes'] += 1
        r['notes_' + n['type']] += 1
        pos = idx.find(nt[:20]) if o else -1
        if pos < 0:
            r['note_missing'] += 1
            continue
        b, a = norm(n['before'])[-10:], norm(n['after'])[:10]
        # 본문 문장 가운데 끼어들었나: 앞 글 바로 뒤(표지 몇 글자 안)에 주석 글이 오고, 그 사이에 뒤 글(문장 나머지)이 없으면 「섞임」
        # (뒤 글이 주석보다 먼저 나오면 문단 끝에 붙인 것 — 예: 「□ NABIC1) 소개 (주: 1) …)」)
        mixed = False
        if b and a:
            a4 = a[:4]
            for mm in re.finditer(re.escape(b), idx.s):
                q = idx.s.find(nt[:20], mm.end())
                gap = idx.s[mm.end():q] if q >= 0 else ''
                # 사이 글이 표지(숫자·「주」)뿐일 때만 — 같은 주석 글이 여러 곳(표 제목마다)에 되풀이될 때 다른 자리 「…4) (외식 업종) (주: 4)」를 잘못 짝짓지 않게
                if q >= 0 and q - mm.end() <= 8 and a4 not in gap and re.fullmatch(r'[0-9주]*', gap):
                    mixed = True
                    break
        if mixed and a:
            r['note_inline_mixed'] += 1
        else:
            li_note = idx.line_of(pos)
            bpos = idx.find(b) if b else -1
            if bpos >= 0 and idx.line_of(bpos) == li_note:
                r['note_same_para'] += 1
            else:
                r['note_separate'] += 1
    for h in g['hf']:
        ht = norm(h['text'])
        if len(ht) < 2:
            continue
        r['hf'] += 1
        pos = idx.find(ht[:20]) if o else -1
        if pos < 0:
            r['hf_missing'] += 1
        else:
            line = idx.lines[idx.line_of(pos)]
            if len(norm(line)) <= len(ht) + 4:
                r['hf_separate'] += 1
            else:
                r['hf_mixed'] += 1
    if g['pagenum']:
        r['pagenum_docs'] = 1
        leaks = sum(1 for l in (o.lines_text if o else []) if PAGE_LINE.match(l))
        gtl = sum(1 for p in g['seq'] if PAGE_LINE.match(p[1]))
        r['pagenum_leak_docs'] = int(leaks > gtl)
    return dict(r) if r else None


# ---------------- P5 그림·글상자·수식 ----------------
IMG = re.compile(r'!\[[^\]]*\]\([^)]*\)|<img\b|\[(?:그림|이미지|image|Image|사진|IMAGE)[^\]]*\]|\((?:그림|이미지)\)')
def score_p5(tool, i, o, g, idx):
    r = collections.Counter()
    if g['pics'] > 0:
        r['pic_docs'] = 1
        n = len(IMG.findall(o.raw)) if o else 0
        r['pic_docs_marked'] = int(n > 0)
        r['pics_gt'] = g['pics']
        r['pics_marked'] = min(n, g['pics'])
    for tb in g['textboxes']:
        for para in tb.split('\n'):
            k = norm(para)
            if len(k) < 4:
                continue
            r['tb_paras'] += 1
            r['tb_chars'] += len(k)
            if o and idx.find(k[:20]) >= 0:
                r['tb_found'] += 1
                r['tb_chars_found'] += len(k)
    for eq in g['equations']:
        k = norm(eq)
        if not k:
            continue
        r['eq'] += 1
        toks = re.findall(r'[가-힣]+|[A-Za-z]+|\d+', eq)
        spans = re.findall(r'\$[^$]{1,400}\$', o.raw) if o else []
        if o and (k in idx.s or any(all(t_ in sp for t_ in toks) for sp in spans)):
            r['eq_found'] += 1
    return dict(r) if r else None


# ---------------- P6 읽는 차례 ----------------
def lis_members(cands):
    """cands: 조각마다 (조각번호, 자리 목록). 조각 하나에서 자리 하나만 쓰는 가장 긴 증가 부분열 → 쓰인 조각 번호 집합."""
    import bisect
    seq = []
    for pi, poss in cands:
        for x in sorted(poss, reverse=True):
            seq.append((x, pi))
    tails, tails_i, parent = [], [], [None] * len(seq)
    for n, (x, pi) in enumerate(seq):
        k = bisect.bisect_left(tails, x)
        if k == len(tails):
            tails.append(x); tails_i.append(n)
        else:
            tails[k] = x; tails_i[k] = n
        parent[n] = tails_i[k - 1] if k > 0 else None
    used = set()
    n = tails_i[-1] if tails_i else None
    while n is not None:
        used.add(seq[n][1]); n = parent[n]
    return used


def score_p6(tool, i, o, g, idx):
    pieces = [(ctx, norm(t)) for ctx, t in g['seq']]
    pieces = [(ctx, p) for ctx, p in pieces if len(p) >= 8]
    if not pieces:
        return None
    cands = []
    found = 0
    for pi, (ctx, p) in enumerate(pieces):
        k = p[:16]
        poss = []
        if o:
            x = idx.find(k)
            while x >= 0 and len(poss) < 50:
                poss.append(x); x = idx.find(k, x + 1)
        if poss:
            found += 1; cands.append((pi, poss))
    used = lis_members(cands)
    tb = [pi for pi, (ctx, p) in enumerate(pieces) if ctx == 'textbox']
    return {'pieces': len(pieces), 'found': found, 'lis': len(used),
            'tb_pieces': len(tb), 'tb_found': sum(1 for pi, _ in cands if pi in set(tb)), 'tb_inorder': sum(1 for pi in tb if pi in used)}


def main():
    lists = {'P1': ids_of('p1_headings'), 'P2': ids_of('p2_bullets'), 'P3': ids_of('p3_tables'),
             'P4': ids_of('p4_notes'), 'P5': ids_of('p5_objects'), 'P6': ids_of('p6_order')}
    runlog = {}
    for tool in TOOLS:
        for tag in ('parse', 'speed'):
            p = f'{W}/raw/run_{tag}_{tool}.jsonl'
            if os.path.exists(p):
                for l in open(p, encoding='utf-8'):
                    d = json.loads(l)
                    if 'id' in d:
                        runlog.setdefault((tool, d['id']), d)
    if len(sys.argv) > 2:
        lists = {k: v for k, v in lists.items() if k in sys.argv[2].split(',')}
    outs = {k: open(f'{W}/raw/score_{k}.jsonl', 'w', encoding='utf-8') for k in lists}
    for tool in TOOLS:
        cache = {}
        for P, ids in lists.items():
            for i in ids:
                g = gt(i)
                if i not in cache:
                    o = load(tool, i)
                    if o is not None:
                        o.lines_text = o.text.split('\n')
                        idx = NormIndex(o)
                    else:
                        idx = None
                    cache[i] = (o, idx)
                o, idx = cache[i]
                if o is None:
                    class E: pass
                    o2 = None
                    idx = NormIndex.__new__(NormIndex); idx.s = ''; idx.lines = []; idx.pos2line = []
                else:
                    o2 = o
                fn = {'P1': lambda: score_p1(tool, i, o2, g), 'P2': lambda: score_p2(tool, i, o2, g, idx),
                      'P3': lambda: score_p3(tool, i, o2, g), 'P4': lambda: score_p4(tool, i, o2, g, idx),
                      'P5': lambda: score_p5(tool, i, o2, g, idx), 'P6': lambda: score_p6(tool, i, o2, g, idx)}[P]
                s = fn()
                if s is None:
                    continue
                rl = runlog.get((tool, i), {})
                s.update({'tool': tool, 'id': i, 'ok': o is not None and bool(rl.get('ok', o is not None)),
                          'err': rl.get('err', '' if o is not None else '결과 없음')})
                outs[P].write(json.dumps(s, ensure_ascii=False) + '\n')
        print('채점', tool, flush=True)


if __name__ == '__main__':
    main()
