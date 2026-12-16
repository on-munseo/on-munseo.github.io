#!/usr/bin/env python3
"""도구 출력(마크다운·HTML·평문)을 같은 꼴로 바꾼다 — 모든 도구에 같은 규칙.

load(tool, id) → Out:
  text    : 꾸밈표(마크다운·HTML 태그)를 걷어 낸 글(줄 단위)
  lines   : 원래 줄(글머리 표지 확인용, 마크다운 접두 그대로)
  heads   : [(단계, 글)] — 마크다운 「# 」 줄, HTML <h1>~<h6>
  tables  : [{'cells':[{r,c,rs,cs,text,own,th}], 'rows', 'cols', 'parent':(표번호,칸번호)|None, 'kind':'gfm'|'html'}]
"""
import json, os, re, html as htmlmod, unicodedata
from lxml import etree, html as lhtml

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def raw_text(tool, i, base=None):
    p = f'{base or W + "/raw/out"}/{tool}/{i}.txt'
    if not os.path.exists(p):
        return None
    s = open(p, encoding='utf-8', errors='replace').read()
    if tool == 'airmang':
        try:
            d = json.loads(s)
            if isinstance(d, dict):
                s = d.get('markdown') or d.get('text') or ''
                if not s and 'chunks' in d:
                    s = '\n\n'.join(c.get('markdown') or c.get('text') or '' for c in d['chunks'])
        except Exception:
            pass
    return s


KEEP = re.compile(r'[^0-9A-Za-z가-힣]')


# 원문자·사용자 영역 글자(한컴 전용 ① 꼴 글자 포함)는 비교에서 뺀다 — 도구마다 ①·1·(1)·빈칸 등으로 달리 바꾸므로
DROP = re.compile('[\u2460-\u24ff\u2776-\u2793\u3200-\u32ff\ue000-\uf8ff\U000f0000-\U0010ffff]')


def norm(s):
    """비교용: 원문자·사용자 영역 글자를 뺀 뒤 NFKC, 한글·영문·숫자만."""
    if not s:
        return ''
    s = DROP.sub('', s)
    s = unicodedata.normalize('NFKC', s)
    return KEEP.sub('', s)


def hangul(s):
    return re.findall(r'[가-힣]', s or '')


# ---------- HTML 표 ----------
def _cell_own_text(td):
    # 칸 안 표(안쪽 표)는 빼고 칸 자체 글
    parts = []
    def walk(el):
        if el.tag == 'table':
            return
        if el.tag == 'br':
            parts.append('\n')
        if el.text:
            parts.append(el.text)
        for c in el:
            walk(c)
            if c.tail:
                parts.append(c.tail)
    if td.text:
        parts.append(td.text)
    for c in td:
        walk(c)
        if c.tail:
            parts.append(c.tail)
    return ''.join(parts)


def html_tables(fragment_root, out, parent=None):
    """lxml 요소 아래의 표들을 out 에 넣는다(바깥 표부터, 안쪽 표는 parent 로 이음)."""
    for tbl in _direct_tables(fragment_root):
        _one_html_table(tbl, out, parent)


def _direct_tables(el):
    res = []
    for c in el:
        if not isinstance(c.tag, str):
            continue
        if c.tag == 'table':
            res.append(c)
        else:
            res.extend(_direct_tables(c))
    return res


def _rows_of(tbl):
    rows = []
    for c in tbl:
        if not isinstance(c.tag, str):
            continue
        if c.tag == 'tr':
            rows.append(c)
        elif c.tag in ('thead', 'tbody', 'tfoot'):
            rows.extend(x for x in c if isinstance(x.tag, str) and x.tag == 'tr')
    return rows


def _one_html_table(tbl, out, parent):
    idx = len(out)
    T = {'cells': [], 'parent': parent, 'kind': 'html'}
    out.append(T)
    occ = set()
    r = 0
    maxc = 0
    for tr in _rows_of(tbl):
        c = 0
        for td in tr:
            if not isinstance(td.tag, str) or td.tag not in ('td', 'th'):
                continue
            while (r, c) in occ:
                c += 1
            try: rs = max(1, int(td.get('rowspan', '1') or 1))
            except: rs = 1
            try: cs = max(1, int(td.get('colspan', '1') or 1))
            except: cs = 1
            for dr in range(rs):
                for dc in range(cs):
                    occ.add((r + dr, c + dc))
            own = _cell_own_text(td)
            cell = {'r': r, 'c': c, 'rs': rs, 'cs': cs, 'own': own, 'th': td.tag == 'th', 'nested': []}
            T['cells'].append(cell)
            ci = len(T['cells']) - 1
            before = len(out)
            html_tables(td, out, (idx, ci))
            cell['nested'] = list(range(before, len(out)))
            c += cs
            maxc = max(maxc, c)
        r += 1
    T['rows'] = max([cc['r'] + cc['rs'] for cc in T['cells']] or [0])
    T['cols'] = max([cc['c'] + cc['cs'] for cc in T['cells']] or [0])


# ---------- 마크다운 GFM 표 ----------
SEP = re.compile(r'^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$')


def split_row(line):
    s = line.strip()
    if s.startswith('|'):
        s = s[1:]
    if s.endswith('|') and not s.endswith('\\|'):
        s = s[:-1]
    cells, cur, esc = [], '', False
    for ch in s:
        if esc:
            cur += ch; esc = False
        elif ch == '\\':
            cur += ch; esc = True
        elif ch == '|':
            cells.append(cur); cur = ''
        else:
            cur += ch
    cells.append(cur)
    return [c.strip() for c in cells]


def md_cell_text(s):
    s = re.sub(r'<br\s*/?>', '\n', s, flags=re.I)
    s = s.replace('\\|', '|')
    return s


def strip_md_inline(s):
    s = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = TAG.sub('', s)  # 진짜 HTML 태그(영문 이름)만 — 「< 표 제목 >」「<참고>」 같은 글은 남긴다
    s = s.replace('\\', '')
    return htmlmod.unescape(s)


TAG = re.compile(r'</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>]*)?/?>')


class Out:
    pass


def parse(tool, s):
    o = Out()
    o.tool = tool
    o.tables = []
    o.heads = []
    o.lines = []
    textlines = []
    if s is None:
        return None
    is_html = tool in ('flamingo', 'dayoooun') or s.lstrip().lower().startswith('<!doctype html') or s.lstrip().lower().startswith('<html')
    if is_html:
        try:
            root = lhtml.fromstring(s)
        except Exception:
            root = None
        if root is not None:
            body = root.find('.//body')
            if body is None:
                body = root
            # 차례대로 블록 걷기
            def walk(el, depth=0):
                for c in el:
                    if not isinstance(c.tag, str):
                        continue
                    t = c.tag
                    if t in ('script', 'style', 'head'):
                        continue
                    if re.match(r'h[1-6]$', t):
                        txt = c.text_content()
                        o.heads.append((int(t[1]), txt)); o.lines.append('#' * int(t[1]) + ' ' + txt); textlines.append(txt)
                    elif t == 'table':
                        before = len(o.tables)
                        _one_html_table(c, o.tables, None)
                        for T in o.tables[before:]:
                            for cell in T['cells']:
                                for ln_ in cell['own'].split('\n'):
                                    o.lines.append(ln_); textlines.append(ln_)
                    elif t in ('p', 'li', 'div', 'pre', 'blockquote', 'ul', 'ol', 'section', 'article', 'span', 'dl', 'dt', 'dd'):
                        if c.find('.//table') is not None or (t in ('ul', 'ol', 'div', 'section', 'article', 'blockquote', 'dl')):
                            if c.text and c.text.strip():
                                o.lines.append(c.text); textlines.append(c.text)
                            walk(c, depth + 1)
                        else:
                            txt = _cell_own_text(c)
                            for ln_ in txt.split('\n'):
                                o.lines.append(ln_); textlines.append(ln_)
                    elif t == 'img':
                        o.lines.append('![img]'); textlines.append('')
                    else:
                        txt = c.text_content()
                        o.lines.append(txt); textlines.append(txt)
            walk(body)
            # 그림 표시
            o.imgs = len(body.findall('.//img'))
        o.text = '\n'.join(textlines)
        o.raw = s
        return o
    # 마크다운/평문: 맨 위 꾸러미 HTML 표(<table>…</table>)를 먼저 떼어 낸다
    o.imgs = 0
    i = 0
    out_lines = []
    pos = 0
    pieces = []
    low = s.lower()
    while True:
        k = low.find('<table', pos)
        if k < 0:
            pieces.append(('md', s[pos:])); break
        pieces.append(('md', s[pos:k]))
        depth = 0; j = k
        while True:
            a = low.find('<table', j); b = low.find('</table', j)
            if b < 0:
                j = len(s); break
            if a >= 0 and a < b:
                depth += 1; j = a + 6
            else:
                depth -= 1; j = low.find('>', b) + 1
                if depth == 0:
                    break
        pieces.append(('html', s[k:j])); pos = j
    for kind, chunk in pieces:
        if kind == 'html':
            try:
                frag = lhtml.fragment_fromstring(chunk, create_parent='div')
                before = len(o.tables)
                html_tables(frag, o.tables)
                for T in o.tables[before:]:
                    for cell in T['cells']:
                        for ln_ in cell['own'].split('\n'):
                            o.lines.append(ln_); textlines.append(htmlmod.unescape(ln_))
            except Exception:
                t = TAG.sub(' ', chunk)
                o.lines.append(t); textlines.append(htmlmod.unescape(t))
            continue
        L = chunk.split('\n')
        n = 0
        while n < len(L):
            line = L[n]
            # GFM 표: 이 줄이 | 로 시작하고 다음 줄이 구분 줄
            if line.strip().startswith('|') and n + 1 < len(L) and SEP.match(L[n + 1]) :
                rows = [split_row(line)]
                m = n + 2
                while m < len(L) and L[m].strip().startswith('|'):
                    rows.append(split_row(L[m])); m += 1
                T = {'cells': [], 'parent': None, 'kind': 'gfm'}
                for r, row in enumerate(rows):
                    for c, cell in enumerate(row):
                        txt = md_cell_text(cell)
                        T['cells'].append({'r': r, 'c': c, 'rs': 1, 'cs': 1, 'own': strip_md_inline(txt), 'th': r == 0, 'nested': []})
                        for ln_ in txt.split('\n'):
                            o.lines.append(ln_); textlines.append(strip_md_inline(ln_))
                T['rows'] = len(rows)
                T['cols'] = max(len(r) for r in rows)
                o.tables.append(T)
                n = m
                continue
            m = re.match(r'^\s{0,3}(#{1,6})\s+(.*)$', line)
            if m:
                o.heads.append((len(m.group(1)), strip_md_inline(m.group(2)).strip()))
            o.imgs += len(re.findall(r'!\[[^\]]*\]\([^)]*\)|<img\b', line))
            o.lines.append(line)
            textlines.append(strip_md_inline(re.sub(r'^\s{0,3}#{1,6}\s+', '', line)))
            n += 1
    o.text = '\n'.join(textlines)
    o.raw = s
    return o


PREAMBLE = re.compile(r'^\s*(\[.*\]|쪽 \d+ · 문단 \d+.*)\s*$')


def strip_preamble(s):
    """도구가 결과 맨 위에 붙이는 안내 줄(「[포맷: …]」「[아래는 …]」「쪽 3 · 문단 32 · 표 4」 꼴)만 뗀다 — 모든 도구에 같은 규칙."""
    L = s.split('\n')
    k = 0
    while k < len(L) and k < 6 and (not L[k].strip() or PREAMBLE.match(L[k])):
        k += 1
    return '\n'.join(L[k:])


def load(tool, i, base=None):
    s = raw_text(tool, i, base)
    if s is None:
        return None
    return parse(tool, strip_preamble(s))


if __name__ == '__main__':
    import sys
    o = load(sys.argv[1], sys.argv[2])
    print('heads', o.heads[:10])
    print('tables', len(o.tables), [(t['rows'], t['cols'], t['kind'], t['parent']) for t in o.tables[:10]])
    print(o.text[:800])
