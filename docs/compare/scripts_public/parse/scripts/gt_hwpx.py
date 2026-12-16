#!/usr/bin/env python3
"""정답 만들기 — HWPX 압축 안의 XML(Contents/header.xml·section*.xml)만 직접 읽는다. 어떤 겨루기 도구도 쓰지 않는다.

쓰임: python gt_hwpx.py <목록(id<TAB>경로)> <출력 폴더> [병렬 수]
문서마다 <출력 폴더>/<id>.json:
  paras   : 본문 문단(표·글상자 밖) — text, style 이름, 개요 단계(outline), 글머리/번호 종류·단계·표지(auto_marker), 쳐 넣은 표지(typed_marker), 왼쪽 들여쓰기
  tables  : 모든 표(표 안의 표 포함) — rows, cols, depth, parent, cells[{r,c,rs,cs,text,own,header,nested}]
  notes   : 각주·미주 {type, text, anchor_para, before, after}
  hf      : 머리말·꼬리말 {type, text}
  pagenum : 쪽 번호 컨트롤 {pos, format, side}
  pics    : 그림 수(본문 쪽), textboxes: 글상자 글 목록, equations: 수식 대본 목록
  multicol: 다단(2단 이상) 쓰임 여부, seq: 원문 차례 글 조각(본문·표 칸·글상자·캡션; 머리말·꼬리말·주석 제외)
"""
import sys, os, json, re, zipfile
from lxml import etree
from multiprocessing import Pool

def ln(el):
    t = el.tag
    return t.rsplit('}', 1)[-1] if isinstance(t, str) else ''

SHAPES = {'rect', 'ellipse', 'arc', 'polygon', 'curve', 'connectLine', 'line', 'textart'}

# ---------- 번호 모양 ----------
HANGUL_SYL = '가나다라마바사아자차카타파하'
HANGUL_JAMO = 'ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ'
CIRC_DIGIT = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'
CIRC_HSYL = '㉮㉯㉰㉱㉲㉳㉴㉵㉶㉷㉸㉹㉺㉻'
CIRC_JAMO = '㉠㉡㉢㉣㉤㉥㉦㉧㉨㉩㉪㉫㉬㉭'
IDEO = '一二三四五六七八九十'

def roman(n):
    vals = [(1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]
    s = ''
    for v, r in vals:
        while n >= v:
            s += r; n -= v
    return s

def fmt_num(n, f):
    f = (f or 'DIGIT').upper()
    try:
        if f == 'DIGIT': return str(n)
        if f == 'CIRCLED_DIGIT': return CIRC_DIGIT[n - 1] if 0 < n <= 20 else str(n)
        if f == 'ROMAN_CAPITAL': return roman(n)
        if f == 'ROMAN_SMALL': return roman(n).lower()
        if f == 'LATIN_CAPITAL': return chr(64 + (n - 1) % 26 + 1)
        if f == 'LATIN_SMALL': return chr(96 + (n - 1) % 26 + 1)
        if f == 'HANGUL_SYLLABLE': return HANGUL_SYL[(n - 1) % 14]
        if f == 'HANGUL_JAMO': return HANGUL_JAMO[(n - 1) % 14]
        if f == 'CIRCLED_HANGUL_SYLLABLE': return CIRC_HSYL[(n - 1) % 14]
        if f == 'CIRCLED_HANGUL_JAMO': return CIRC_JAMO[(n - 1) % 14]
        if f == 'IDEOGRAPH': return IDEO[n - 1] if 0 < n <= 10 else str(n)
        if f == 'CIRCLED_LATIN_SMALL': return chr(0x24D0 + (n - 1) % 26)
        if f == 'CIRCLED_LATIN_CAPITAL': return chr(0x24B6 + (n - 1) % 26)
    except Exception:
        pass
    return str(n)

# ---------- 머리(header.xml) ----------
def parse_header(z):
    H = {'paraPr': {}, 'style': {}, 'numbering': {}, 'bullet': {}}
    try:
        root = etree.fromstring(z.read('Contents/header.xml'))
    except Exception:
        return H
    for el in root.iter():
        n = ln(el)
        if n == 'paraPr':
            hd = None; left = 0
            for c in el.iter():
                cn = ln(c)
                if cn == 'heading' and hd is None:
                    hd = (c.get('type', 'NONE'), c.get('idRef', '0'), int(c.get('level', '0') or 0))
                elif cn == 'left' and c.getparent() is not None and ln(c.getparent()) == 'margin':
                    try: left = int(c.get('value', '0'))
                    except: pass
            H['paraPr'][el.get('id')] = {'heading': hd or ('NONE', '0', 0), 'left': left}
        elif n == 'style':
            H['style'][el.get('id')] = {'name': el.get('name', ''), 'eng': el.get('engName', ''), 'type': el.get('type', '')}
        elif n == 'numbering':
            heads = {}
            for c in el:
                if ln(c) == 'paraHead':
                    lv = int(c.get('level', '0') or 0)
                    heads[lv] = {'fmt': c.get('numFormat', 'DIGIT'), 'text': (c.text or ''), 'start': int(c.get('start', '1') or 1)}
            H['numbering'][el.get('id')] = {'start': int(el.get('start', '0') or 0), 'heads': heads}
        elif n == 'bullet':
            H['bullet'][el.get('id')] = el.get('char', '')
    return H

STYLE_HEAD = re.compile(r'^(개요|Outline)\s*(\d+)$', re.I)
STYLE_TITLE = re.compile(r'(제목|Heading|Title)\s*(\d*)', re.I)
TYPED = '□■○●◦◎◇◆▪▫▶►▷▸•·∙ㆍ-–—※*➊➋➌➍➎①②③④⑤⑥⑦⑧⑨⑩❶❷❸❹❺'

class Doc:
    def __init__(self, z):
        self.H = parse_header(z)
        self.paras = []; self.tables = []; self.notes = []; self.hf = []; self.pagenum = []
        self.pics = 0; self.pics_hf = 0; self.textboxes = []; self.equations = []; self.multicol = 0
        self.seq = []; self.captions = []
        self.counters = {}  # numbering id -> {level: n}
        self.outline_num = None
        self.others = 0

    # 글 조각 모으기 -------------------------------------------------
    def t_text(self, t):
        s = t.text or ''
        for c in t:
            n = ln(c)
            if n == 'tab': s += '\t'
            elif n == 'lineBreak': s += '\n'
            elif n in ('fwSpace', 'nbSpace'): s += ' '
            elif n == 'hyphen': s += '-'
            s += c.tail or ''
        return s

    def sublist_paras(self, el):
        for c in el:
            if ln(c) == 'subList':
                return [p for p in c if ln(p) == 'p']
        return []

    def plain_of(self, el, ctx):
        """subList 안 문단들을 ctx 로 처리하고 글을 돌려준다."""
        out = []
        for p in self.sublist_paras(el):
            t, nh = self.para(p, ctx)
            out.append(t)
        return '\n'.join(out)

    def para(self, p, ctx, top=False):
        """문단 하나를 읽어 글을 돌려준다. 안에 든 표·글상자·주석 등은 따로 모은다."""
        text = ''
        emitted = 0  # seq 에 이미 낸 글 길이(표 앞 글)
        notes_here = []
        for run in p:
            if ln(run) != 'run':
                continue
            for c in run:
                n = ln(c)
                if n == 't':
                    text += self.t_text(c)
                elif n == 'ctrl':
                    for cc in c:
                        cn = ln(cc)
                        if cn in ('footNote', 'endNote'):
                            nt = self.plain_of(cc, 'note')
                            notes_here.append({'type': 'foot' if cn == 'footNote' else 'end', 'text': nt, 'pos': len(text)})
                        elif cn in ('header', 'footer'):
                            ht = self.plain_of(cc, 'hf')
                            self.hf.append({'type': cn, 'apply': cc.get('applyPageType', ''), 'text': ht})
                        elif cn == 'pageNum':
                            self.pagenum.append({'pos': cc.get('pos'), 'format': cc.get('formatType'), 'side': cc.get('sideChar')})
                        elif cn == 'colPr':
                            try:
                                if int(cc.get('colCount', '1')) > 1 and ctx == 'body': self.multicol += 1
                            except: pass
                elif n == 'tbl':
                    if ctx == 'body' and text[emitted:].strip():
                        self.seq.append(('body', text[emitted:]))
                    emitted = len(text)
                    self.table(c, ctx)
                elif n == 'pic':
                    if ctx in ('hf', 'note'): self.pics_hf += 1
                    else: self.pics += 1
                    self.caption(c, ctx)
                elif n in SHAPES:
                    self.shape(c, ctx)
                elif n == 'container':
                    for cc in c.iter():
                        if ln(cc) == 'drawText':
                            self.drawtext(cc, ctx)
                        elif ln(cc) == 'pic' and cc is not c:
                            if ctx in ('hf', 'note'): self.pics_hf += 1
                            else: self.pics += 1
                elif n == 'equation':
                    sc = ''.join(x.text or '' for x in c if ln(x) == 'script')
                    if ctx not in ('hf', 'note'): self.equations.append(sc)
                elif n == 'compose':
                    text += c.get('composeText', '')
                elif n == 'dutmal':
                    for x in c:
                        if ln(x) == 'mainText': text += x.text or ''
                elif n in ('ole', 'video', 'chart'):
                    self.others += 1
        self._emitted = emitted
        return text, notes_here

    def caption(self, el, ctx):
        for c in el:
            if ln(c) == 'caption':
                t = self.plain_of(c, 'caption' if ctx == 'body' else ctx)
                if t.strip():
                    self.captions.append(t)
                    if ctx in ('body', 'cell', 'textbox'): self.seq.append(('caption', t))

    def drawtext(self, dt, ctx):
        live = ctx not in ('hf', 'note')
        sub = 'textbox' if live else ctx
        texts = []
        for c in dt:
            if ln(c) == 'subList':
                for p in c:
                    if ln(p) == 'p':
                        t, nh = self.para(p, sub)
                        texts.append(t)
                        if live and t.strip(): self.seq.append(('textbox', t))
        if live:
            self.textboxes.append('\n'.join(texts))
        return texts

    def shape(self, el, ctx):
        for c in el:
            if ln(c) == 'drawText':
                self.drawtext(c, ctx)
        self.caption(el, ctx)

    def table(self, tbl, ctx, parent=None):
        idx = len(self.tables)
        depth = 0 if parent is None else self.tables[parent[0]]['depth'] + 1
        T = {'rows': int(tbl.get('rowCnt', '0') or 0), 'cols': int(tbl.get('colCnt', '0') or 0), 'depth': depth,
             'parent': parent, 'ctx': ctx, 'cells': [], 'repeatHeader': tbl.get('repeatHeader')}
        self.tables.append(T)
        for tr in tbl:
            if ln(tr) != 'tr':
                continue
            for tc in tr:
                if ln(tc) != 'tc':
                    continue
                r = c_ = 0; rs = cs = 1
                for x in tc:
                    if ln(x) == 'cellAddr':
                        r = int(x.get('rowAddr', '0') or 0); c_ = int(x.get('colAddr', '0') or 0)
                    elif ln(x) == 'cellSpan':
                        rs = int(x.get('rowSpan', '1') or 1); cs = int(x.get('colSpan', '1') or 1)
                cell = {'r': r, 'c': c_, 'rs': rs, 'cs': cs, 'header': tc.get('header') == '1', 'nested': []}
                T['cells'].append(cell)
                ci = len(T['cells']) - 1
                own = []
                for x in tc:
                    if ln(x) == 'subList':
                        for p in x:
                            if ln(p) != 'p':
                                continue
                            # 칸 안 문단: 표 안의 표는 따로
                            before = len(self.tables)
                            t, nh = self.para_in_cell(p, (idx, ci), ctx)
                            own.append(t)
                            for k in range(before, len(self.tables)):
                                if self.tables[k]['parent'] == (idx, ci):
                                    cell['nested'].append(k)
                cell['own'] = '\n'.join(own)
        self.caption(tbl, ctx)
        return idx

    def para_in_cell(self, p, parent, ctx):
        # 칸 안 문단: 칸 글은 seq 에 문단마다 넣는다(머리말·꼬리말·주석 안 표는 빼고)
        live = ctx not in ('hf', 'note')
        text, nh = self._para_cell(p, parent, live, ctx)
        if live and text[self._cemitted:].strip(): self.seq.append(('cell', text[self._cemitted:]))
        for n in nh:
            n['ctx'] = 'cell'; n['anchor_para'] = None; n['before'] = text[:n['pos']][-30:]; n['after'] = text[n['pos']:][:30]
            if live: self.notes.append(n)
        return text, nh

    def _para_cell(self, p, parent, live=True, tctx='body'):
        sub = 'cell' if live else tctx
        emitted = 0
        text = ''; notes_here = []
        for run in p:
            if ln(run) != 'run':
                continue
            for c in run:
                n = ln(c)
                if n == 't':
                    text += self.t_text(c)
                elif n == 'ctrl':
                    for cc in c:
                        cn = ln(cc)
                        if cn in ('footNote', 'endNote'):
                            notes_here.append({'type': 'foot' if cn == 'footNote' else 'end', 'text': self.plain_of(cc, 'note'), 'pos': len(text)})
                elif n == 'tbl':
                    if live and text[emitted:].strip(): self.seq.append(('cell', text[emitted:]))
                    emitted = len(text)
                    self.table(c, sub, parent)
                elif n == 'pic':
                    if live: self.pics += 1
                    else: self.pics_hf += 1
                    self.caption(c, sub)
                elif n in SHAPES:
                    self.shape(c, sub)
                elif n == 'container':
                    for cc in c.iter():
                        if ln(cc) == 'drawText': self.drawtext(cc, sub)
                        elif ln(cc) == 'pic':
                            if live: self.pics += 1
                            else: self.pics_hf += 1
                elif n == 'equation':
                    if live: self.equations.append(''.join(x.text or '' for x in c if ln(x) == 'script'))
                elif n == 'compose':
                    text += c.get('composeText', '')
        self._cemitted = emitted
        return text, notes_here

    # 본문 문단 ------------------------------------------------------
    def body_para(self, p):
        pp = self.H['paraPr'].get(p.get('paraPrIDRef'), {'heading': ('NONE', '0', 0), 'left': 0})
        st = self.H['style'].get(p.get('styleIDRef'), {'name': '', 'eng': ''})
        text, notes_here = self.para(p, 'body')
        emitted = self._emitted
        htype, hid, hlv = pp['heading']
        outline = None
        if htype == 'OUTLINE':
            outline = hlv + 1
        else:
            m = STYLE_HEAD.match(st['name'].strip()) or STYLE_HEAD.match(st['eng'].strip())
            if m: outline = int(m.group(2))
        title_style = None
        m = STYLE_TITLE.search(st['name']) or STYLE_TITLE.search(st['eng'])
        if m and '차례' not in st['name'] and 'TOC' not in st['eng'].upper():
            title_style = int(m.group(2)) if m.group(2) else 1
        auto = None
        if htype in ('NUMBER', 'OUTLINE', 'BULLET') and text.strip():
            auto = self.marker(htype, hid, hlv)
        s = text.strip()
        typed = s[0] if s and s[0] in TYPED else None
        rec = {'i': len(self.paras), 'text': text, 'style': st['name'], 'outline': outline, 'title_style': title_style,
               'head': htype, 'level': hlv + 1, 'auto_marker': auto, 'typed_marker': typed, 'left': pp['left']}
        self.paras.append(rec)
        if text[emitted:].strip():
            self.seq.append(('body', text[emitted:]))
        for n in notes_here:
            n['anchor_para'] = rec['i']; n['before'] = text[:n['pos']][-30:]; n['after'] = text[n['pos']:][:30]; n['ctx'] = 'body'
            self.notes.append(n)

    def marker(self, htype, hid, hlv):
        if htype == 'BULLET':
            return self.H['bullet'].get(hid, '') or '•'
        nid = hid if htype == 'NUMBER' else (self.outline_num or '1')
        num = self.H['numbering'].get(nid)
        if not num:
            return None
        lv = hlv + 1
        cnt = self.counters.setdefault(nid, {})
        head = num['heads'].get(lv)
        start = head['start'] if head else 1
        cnt[lv] = cnt.get(lv, start - 1) + 1
        for k in list(cnt):
            if k > lv: del cnt[k]
        if not head:
            return None
        fmt_s = head['text']
        def rep(m):
            k = int(m.group(1))
            h = num['heads'].get(k, {'fmt': 'DIGIT', 'start': 1})
            return fmt_num(cnt.get(k, h['start']), h['fmt'])
        return re.sub(r'\^(\d+)', rep, fmt_s)


def section_names(z):
    names = [n for n in z.namelist() if re.match(r'Contents/section\d+\.xml$', n)]
    return sorted(names, key=lambda n: int(re.findall(r'\d+', n)[-1]))


def build(path):
    z = zipfile.ZipFile(path)
    D = Doc(z)
    for sn in section_names(z):
        root = etree.fromstring(z.read(sn))
        # 개요 번호 모양: secPr outlineShapeIDRef
        for el in root.iter():
            if ln(el) == 'secPr':
                D.outline_num = el.get('outlineShapeIDRef') or D.outline_num
                break
        for p in root:
            if ln(p) == 'p':
                D.body_para(p)
    return {'paras': D.paras, 'tables': D.tables, 'notes': D.notes, 'hf': D.hf, 'pagenum': D.pagenum,
            'pics': D.pics, 'pics_hf': D.pics_hf, 'textboxes': D.textboxes, 'equations': D.equations,
            'multicol': D.multicol, 'captions': D.captions, 'others': D.others, 'sections': len(section_names(z)),
            'seq': D.seq}


def job(args):
    i, p, outdir = args
    try:
        g = build(p)
        g['id'] = i
        with open(f'{outdir}/{i}.json', 'w', encoding='utf-8') as f:
            json.dump(g, f, ensure_ascii=False)
        return i, True, ''
    except Exception as e:
        return i, False, f'{type(e).__name__}: {e}'


if __name__ == '__main__':
    lst, outdir = sys.argv[1], sys.argv[2]
    nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    os.makedirs(outdir, exist_ok=True)
    items = [l.rstrip('\n').split('\t')[:2] for l in open(lst, encoding='utf-8') if l.strip() and not l.startswith('#')]
    bad = 0
    with Pool(nproc) as pool:
        for i, ok, err in pool.imap_unordered(job, [(i, p, outdir) for i, p in items], chunksize=4):
            if not ok:
                bad += 1; print('실패', i, err, file=sys.stderr)
    print('정답 만듦', len(items) - bad, '실패', bad)
