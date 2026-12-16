#!/usr/bin/env python3
"""요약 JSON → 결과 문서에 넣을 마크다운 표(raw/tables_parse.md, raw/tables_speed_<회차>.md). 숫자는 손으로 옮기지 않는다."""
import json, os, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {'onmunseo': 'On 문서 0.3.9', 'kordoc': 'kordoc 4.25.87', 'treesoop': 'treesoop hwp-mcp 0.3.0', 'airmang': 'hwpx-mcp-server 8.3.1(PyPI)',
         'flamingo': 'flamingo hwpx-mcp 0.5.6', 'dayoooun': 'dayoooun hwpx-mcp 0.3.7', 'pyhwpx': 'python-hwpx 7.3.1', 'clawhwp': 'claw-hwp 스킬',
         'jkf87': 'jkf87 hwpx-skill', 'imsebeom': 'imsebeom hwpx-skills', 'jkf87mcp': 'jkf87 hwp-mcp'}
ORDER = ['onmunseo', 'kordoc', 'treesoop', 'airmang', 'flamingo', 'dayoooun', 'pyhwpx', 'clawhwp', 'jkf87', 'imsebeom', 'jkf87mcp']

# 표 머리에 보일 쉬운 이름(값은 그대로, 이름만 바꿈)
LABELS = {
    '개요_제목으로': '개요 문단→제목(%)', '개요_단계맞음': '개요 단계 맞음(%)', '제목모양_제목으로': '제목 모양 문단→제목(%)',
    '제목줄_정밀도': '# 줄 중 원문 제목(%)', 'fail': '읽기 실패(문서)',
    '쳐넣은_나옴': '쳐 넣은 글머리 문단 나옴(%)', '쳐넣은_표지': '쳐 넣은 표지 남음(%)', '자동_나옴': '자동 글머리 문단 나옴(%)',
    '자동_표지_정확': '자동 표지 맞음(%)', '차례_맞음': '차례 맞음(%)',
    '자료표_표로_냄': '표로 냄(%)', '자료표_행열_맞음': '줄·칸 수 맞음(%)', '자료표_칸위치': '칸 위치(%)', '자료표_칸위치_밀림허용': '칸 위치·밀림 허용(%)',
    '자료표_칸글_위치무관': '칸 글·위치 무관(%)', '자료표_합친칸': '합친 칸(%)', '자료표_빈칸자리': '빈 칸 자리(%)', '자료표_머리칸_th': '머리 칸 th(%)',
    '표안의표_칸안에': '표 안의 표가 칸 안에(%)',
    '표로_냄': '표로 냄(%)', '행열_맞음': '줄·칸 수 맞음(%)', '칸위치_글_맞음': '칸 위치(%)', '칸위치_밀림허용': '칸 위치·밀림 허용(%)',
    '칸글_위치무관': '칸 글·위치 무관(%)', '합친칸_맞음': '합친 칸(%)', '빈칸_자리_맞음': '빈 칸 자리(%)', '머리칸_th': '머리 칸 th(%)', '표안의표_표로': '표 안의 표를 표로(%)',
    '주석_따로': '주석 따로(%)', '주석_문단끝': '주석 문단 끝(%)', '주석_문장가운데_섞임': '주석 문장 가운데 섞임(%)', '주석_빠짐': '주석 빠짐(%)',
    '머리꼬리_따로': '머리말 따로(%)', '머리꼬리_빠짐': '머리말 빠짐(%)', '쪽번호_새어나옴': '쪽 번호 줄 새어 나옴(문서 %)',
    '그림자리_문서': '그림 자리(문서 %)', '그림자리_수': '그림 자리(그림 %)', '글상자_문단': '글상자 문단(%)', '글상자_글자': '글상자 글자(%)', '수식': '수식(%)',
    '나옴': '조각 나옴(%)', '차례_맞음_전체대비': '차례 맞음·전체(%)', '차례_맞음_나온것중': '차례 맞음·나온 것 중(%)', '글상자_나옴': '글상자 조각 나옴(%)', '글상자_차례맞음': '글상자 차례 맞음(%)',
    '음절_재현율': '음절 재현율(%)', '음절_정밀도': '음절 정밀도(%)', '음절_F1': '음절 F1(%)', '이음_재현율': '두 음절 이음 재현율(%)',
    '표칸_재현율': '표 칸 재현율(%)', '자료표칸_재현율': '자료 표 칸 재현율(%)', '쪽번호줄_남은문서': '쪽 번호 줄 남은 문서', '기능없음_실패': '실패(문서)',
    '문서평균_음절재현율(실패=0)': '음절 재현율 문서 평균(실패=0, %)', '문서평균_표칸(실패=0)': '표 칸 문서 평균(실패=0, %)', '문단칸_나옴': '문단·칸 나옴(%)',
    '표칸이_표로': '표 칸이 표로(%)', '실패·기능없음': '실패(문서)', '제목_#': '제목 스타일→#(%)',
    '빈결과': '빈 결과', '시간넘김': '시간 넘김', '가운데_초': '가운데(초)', '95%_초': '95%(초)', '합계_초(시도 전부)': '합계(초, 시도 전부)',
    '최대RSS_MB': '최대 RSS(MB)', 'load(1분)_전→후': 'load(1분) 전→후',
}


def fmt(v, nd=1):
    if v is None: return '—'
    if isinstance(v, float): return f'{v:.{nd}f}'
    return str(v)


def table(rows, cols, higher=None, lower=None, nd=None):
    """rows: [(이름, {열: 값})]. higher/lower: 굵게 할 열(큰 값/작은 값이 1등). nd: 열별 소수 자리."""
    nd = nd or {}
    higher = higher or []; lower = lower or []
    best = {}
    for c in cols:
        vals = [r[1].get(c) for r in rows if isinstance(r[1].get(c), (int, float))]
        if not vals: continue
        if c in higher: best[c] = max(vals)
        if c in lower: best[c] = min(vals)
    out = ['| 도구 | ' + ' | '.join(LABELS.get(c, c) for c in cols) + ' |', '|---|' + '---|' * len(cols)]
    for name, d in rows:
        cells = []
        for c in cols:
            v = d.get(c)
            s = fmt(v, nd.get(c, 1))
            if c in best and isinstance(v, (int, float)) and v == best[c] and v is not None:
                s = f'**{s}**'
            cells.append(s)
        out.append(f'| {name} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(out)


def parse_tables():
    S = json.load(open(f'{W}/raw/summary_parse.json', encoding='utf-8'))
    P7 = json.load(open(f'{W}/raw/summary_P7.json', encoding='utf-8'))
    P8 = json.load(open(f'{W}/raw/summary_P8.json', encoding='utf-8'))
    md = []
    def rows(P, keys):
        r = []
        for t in ORDER:
            if t in S and P in S[t]:
                r.append((NAMES[t], {k: S[t][P].get(k) for k in keys}))
        return r
    # P1
    k1 = ['개요_제목으로', '개요_단계맞음', '제목모양_제목으로', '제목줄_정밀도', 'fail']
    md.append('### P1 제목 단계\n' + table(rows('P1', k1), k1, higher=k1[:4], lower=['fail']))
    k2 = ['쳐넣은_나옴', '쳐넣은_표지', '자동_나옴', '자동_표지_정확', '차례_맞음', 'fail']
    md.append('### P2 글머리 단계\n' + table(rows('P2', k2), k2, higher=k2[:5], lower=['fail']))
    k3 = ['자료표_표로_냄', '자료표_행열_맞음', '자료표_칸위치', '자료표_칸위치_밀림허용', '자료표_칸글_위치무관', '자료표_합친칸', '자료표_빈칸자리', '자료표_머리칸_th', '표안의표_칸안에', 'fail']
    md.append('### P3 표 세부 — 자료 표(글 있는 칸 4개 이상·40% 이상)\n' + table(rows('P3', k3), k3, higher=k3[:-1], lower=['fail']))
    k3b = ['표로_냄', '행열_맞음', '칸위치_글_맞음', '칸위치_밀림허용', '칸글_위치무관', '합친칸_맞음', '빈칸_자리_맞음', '머리칸_th', '표안의표_표로']
    md.append('### P3 표 세부 — 2x2 이상 표 전부(꾸밈 틀 표 포함)\n' + table(rows('P3', k3b), k3b, higher=k3b))
    k4 = ['주석_따로', '주석_문단끝', '주석_문장가운데_섞임', '주석_빠짐', '머리꼬리_따로', '머리꼬리_빠짐', '쪽번호_새어나옴', 'fail']
    md.append('### P4 각주·미주·머리말·꼬리말\n' + table(rows('P4', k4), k4, lower=['주석_문장가운데_섞임', '주석_빠짐', '쪽번호_새어나옴', 'fail']))
    k5 = ['그림자리_문서', '그림자리_수', '글상자_문단', '글상자_글자', '수식', 'fail']
    md.append('### P5 그림·글상자·수식\n' + table(rows('P5', k5), k5, higher=k5[:5], lower=['fail']))
    k6 = ['나옴', '차례_맞음_전체대비', '차례_맞음_나온것중', '글상자_나옴', '글상자_차례맞음', 'fail']
    md.append('### P6 읽는 차례(글상자 문서)\n' + table(rows('P6', k6), k6, higher=k6[:5], lower=['fail']))
    # P7
    r7 = []
    for t in ORDER:
        if t in P7:
            v = P7[t]
            if v.get('기능') == '없음':
                r7.append((NAMES[t], {'음절_재현율': '기능 없음'}))
            else:
                r7.append((NAMES[t], v))
    k7 = ['음절_재현율', '음절_정밀도', '음절_F1', '이음_재현율', '표칸_재현율', '자료표칸_재현율', '쪽번호줄_남은문서', '기능없음_실패']
    md.append('### P7 PDF 파싱(50개)\n' + table(r7, k7, higher=k7[:6], lower=['쪽번호줄_남은문서', '기능없음_실패']))
    # P8
    for f in ('docx', 'xlsx', 'pptx'):
        r8 = []
        for t in ORDER:
            if t in P8 and f in P8[t]:
                v = P8[t][f]
                if v.get('기능') or v.get('빈결과') == v.get('문서'):
                    r8.append((NAMES[t], {'문서평균_음절재현율(실패=0)': '기능 없음' if v.get('기능') else '빈 결과(기능 없음)'}))
                else:
                    r8.append((NAMES[t], v))
        k8 = ['문서평균_음절재현율(실패=0)', '문서평균_표칸(실패=0)', '음절_정밀도', '문단칸_나옴', '표칸이_표로', '실패·기능없음'] + (['제목_#'] if f == 'docx' else [])
        md.append(f'### P8 {f}(20개)\n' + table(r8, k8, higher=[k for k in k8 if k != '실패·기능없음'], lower=['실패·기능없음']))
    open(f'{W}/raw/tables_parse.md', 'w', encoding='utf-8').write('\n\n'.join(md) + '\n')
    print('raw/tables_parse.md')


def speed_tables(R):
    S = json.load(open(f'{W}/raw/summary_speed_{R}.json', encoding='utf-8'))
    md = []
    for L, title in (('hwpx300', 'HWPX 300개'), ('hwp_all', 'HWP 194개(PDF 짝 있는 것 전부)')):
        rows = []
        for t in ORDER:
            if t in S and L in S[t]:
                v = dict(S[t][L])
                v['load(1분)_전→후'] = f"{v['load_전'][0] if v['load_전'] else '?'}→{v['load_후'][0] if v['load_후'] else '?'}"
                if v['성공'] <= v['문서'] / 2:  # 다 실패한 도구는 굵게 견주지 않게 시간·메모리 값을 글로
                    for kk in ('합계_초(시도 전부)', '최대RSS_MB'):
                        v[kk] = f"{v[kk]}" + ' (실패)'
                rows.append((NAMES[t], v))
        k = ['성공', '빈결과', '오류', '시간넘김', '가운데_초', '95%_초', '합계_초(시도 전부)', '최대RSS_MB', 'load(1분)_전→후']
        md.append(f'### {title}\n' + table(rows, k, higher=['성공'], lower=['빈결과', '오류', '시간넘김', '가운데_초', '95%_초', '합계_초(시도 전부)', '최대RSS_MB'],
                                             nd={'가운데_초': 4, '95%_초': 4, '합계_초(시도 전부)': 2, '최대RSS_MB': 0}))
    open(f'{W}/raw/tables_speed_{R}.md', 'w', encoding='utf-8').write('\n\n'.join(md) + '\n')
    print(f'raw/tables_speed_{R}.md')


def overview():
    """한눈에 보기: 줄 = 잰 것, 칸 = 도구. 줄마다 가장 좋은 값 굵게(동점 모두)."""
    S = json.load(open(f'{W}/raw/summary_parse.json', encoding='utf-8'))
    P7 = json.load(open(f'{W}/raw/summary_P7.json', encoding='utf-8'))
    P8 = json.load(open(f'{W}/raw/summary_P8.json', encoding='utf-8'))
    fails = {}
    for t in ORDER:
        p = f'{W}/raw/run_parse_{t}.jsonl'
        if os.path.exists(p):
            fails[t] = sum(1 for l in open(p, encoding='utf-8') if '"ok": false' in l)
    def g(P, k):
        def f(t):
            d = S.get(t, {}).get(P, {})
            if P == 'P3' and d.get('표로_냄') == 0:
                return '표 구조 없음'  # 표를 표 꼴로 내지 않는 도구(칸 글을 줄글로 냄)
            return d.get(k)
        return f
    def nf(v):  # 기능 없음 표시
        return v
    def p4ok(t):
        d = S.get(t, {}).get('P4')
        if not d: return None
        a, b = d.get('주석_따로'), d.get('주석_문단끝')
        return None if a is None else round(a + (b or 0), 1)
    def p7(k):
        def f(t):
            v = P7.get(t, {})
            return '기능 없음' if v.get('기능') == '없음' else v.get(k)
        return f
    def p8(fm, k):
        def f(t):
            v = P8.get(t, {}).get(fm, {})
            if not v: return None
            if v.get('기능') or v.get('빈결과') == v.get('문서'): return '기능 없음'
            return v.get(k)
        return f
    base = S['onmunseo']  # 정답 개수(모든 도구에 같음)
    def n(P, k): return f"{base[P][k]:,}"
    ROWS = [
        (f"P1 개요 문단을 # 제목으로(%) · {n('P1', '개요_n')}개", g('P1', '개요_제목으로'), 'hi'),
        ('P1 # 제목 줄 가운데 원문 제목(%)', g('P1', '제목줄_정밀도'), 'hi'),
        (f"P2 자동 글머리·번호 표지 맞음(%) · {n('P2', 'auto')}개", g('P2', '자동_표지_정확'), 'hi'),
        (f"P2 쳐 넣은 글머리(□○-) 표지 남음(%) · {n('P2', 'typed')}개", g('P2', '쳐넣은_표지'), 'hi'),
        (f"P3 자료 표 칸 위치 맞음(%) · {n('P3', '자료표_n')}표", g('P3', '자료표_칸위치'), 'hi'),
        ('P3 자료 표 칸 위치(통째 밀림 허용, %)', g('P3', '자료표_칸위치_밀림허용'), 'hi'),
        ('P3 자료 표 합친 칸 맞음(%)', g('P3', '자료표_합친칸'), 'hi'),
        ('P3 자료 표 빈 칸 자리 맞음(%)', g('P3', '자료표_빈칸자리'), 'hi'),
        ('P3 표 안의 표가 칸 안에(%)', g('P3', '표안의표_칸안에'), 'hi'),
        (f"P4 각주가 나오고 본문 문장을 안 끊음(따로+문단 끝, %) · {n('P4', 'notes')}개", p4ok, 'hi'),
        ('P4 각주 빠짐(%)', g('P4', '주석_빠짐'), 'lo'),
        ('P5 그림 자리 표시(문서 %)', g('P5', '그림자리_문서'), 'hi'),
        (f"P5 글상자 글 나옴(문단 %) · {n('P5', 'tb_paras')}개", g('P5', '글상자_문단'), 'hi'),
        (f"P5 수식 나옴(%) · {n('P5', 'eq')}개", g('P5', '수식'), 'hi'),
        (f"P6 원문 차례 지킴(조각 %) · {n('P6', 'pieces')}개", g('P6', '차례_맞음_전체대비'), 'hi'),
        ('P6 글상자 조각 차례 맞음(%)', g('P6', '글상자_차례맞음'), 'hi'),
        ('P7 PDF 한글 음절 F1(%) · 50개', p7('음절_F1'), 'hi'),
        ('P7 PDF 표 칸 재현율(%)', p7('표칸_재현율'), 'hi'),
        ('P8 워드 음절 재현율(문서 평균, 실패=0)', p8('docx', '문서평균_음절재현율(실패=0)'), 'hi'),
        ('P8 워드 제목 # (%)', p8('docx', '제목_#'), 'hi'),
        ('P8 엑셀 음절 재현율(문서 평균, 실패=0)', p8('xlsx', '문서평균_음절재현율(실패=0)'), 'hi'),
        ('P8 파워포인트 음절 재현율(문서 평균, 실패=0)', p8('pptx', '문서평균_음절재현율(실패=0)'), 'hi'),
        ('읽기 실패·거부(P1~P6 문서 446개 중)', lambda t: fails.get(t), 'lo'),
    ]
    cols = [t for t in ORDER if t in S]
    out = ['| 잰 것 | ' + ' | '.join(NAMES[t] for t in cols) + ' |', '|---|' + '---|' * len(cols)]
    for title, fn, how in ROWS:
        vals = {t: fn(t) for t in cols}
        nums = [v for v in vals.values() if isinstance(v, (int, float))]
        best = (max(nums) if how == 'hi' else min(nums)) if nums else None
        cells = []
        for t in cols:
            v = vals[t]
            s_ = fmt(v)
            if isinstance(v, (int, float)) and v == best:
                s_ = f'**{s_}**'
            cells.append(s_)
        out.append(f'| {title} | ' + ' | '.join(cells) + ' |')
    open(f'{W}/raw/table_overview.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('raw/table_overview.md')


def rounds_table(Rs):
    """회차 여러 개를 한 표로: 값은 회차들의 가운데값, 괄호 안은 회차 사이 범위(가장 작은 값~가장 큰 값)."""
    import statistics
    Ss = {R: json.load(open(f'{W}/raw/summary_speed_{R}.json', encoding='utf-8')) for R in Rs}
    md = []
    def num(x, nd=3):
        return f'{x:.{nd}f}' if isinstance(x, (int, float)) else '—'
    for L, title in (('hwpx300', 'HWPX 300개'), ('hwp_all', 'HWP 194개')):
        out = [f'| 도구 | 성공 / 시도 | 실패(빈 결과·오류·시간 넘김) | 문서당 가운데(초) | 문서당 95%(초) | 합계(초, 시도 전부) | 최대 RSS(MB) |',
               '|---|---|---|---|---|---|---|']
        rows = []
        for t in ORDER:
            vs = [Ss[R][t][L] for R in Rs if t in Ss[R] and L in Ss[R][t]]
            if not vs: continue
            def agg(k):
                xs = [v[k] for v in vs if isinstance(v.get(k), (int, float))]
                if not xs: return None, None, None
                return statistics.median(xs), min(xs), max(xs)
            med, p95, tot = agg('가운데_초'), agg('95%_초'), agg('합계_초(시도 전부)')
            rss = max(v['최대RSS_MB'] for v in vs)
            ok = [v['성공'] for v in vs]; n = vs[0]['문서']
            fails = [f"{v['빈결과']}·{v['오류']}·{v['시간넘김']}" for v in vs]
            rows.append((t, med, p95, tot, rss, ok, n, fails))
        # 굵게(가장 좋은 값)는 절반 넘게 성공한 도구끼리만 견준다(다 실패한 도구의 짧은 시간·작은 메모리는 견주지 않음)
        el = [r for r in rows if min(r[5]) > r[6] / 2]
        bm = min((r[1][0] for r in el if r[1][0] is not None), default=None)
        bp = min((r[2][0] for r in el if r[2][0] is not None), default=None)
        bt = min((r[3][0] for r in el if r[3][0] is not None), default=None)
        br = min((r[4] for r in el), default=None)
        for t, med, p95, tot, rss, ok, n, fails in rows:
            def cell(a, best, nd=3):
                if a[0] is None: return '—'
                s_ = num(a[0], nd)
                if a[0] == best and min(ok) > n / 2: s_ = f'**{s_}**'
                if len(Rs) > 1: s_ += f' ({num(a[1], nd)}~{num(a[2], nd)})'
                return s_
            okc = '/'.join(str(x) for x in ok) + f' / {n}'
            fc = ' , '.join(sorted(set(fails))) if len(set(fails)) > 1 else fails[0]
            rs = f'{rss:.0f}'
            if rss == br and min(ok) > n / 2: rs = f'**{rs}**'
            out.append(f'| {NAMES[t]} | {okc} | {fc} | {cell(med, bm)} | {cell(p95, bp)} | {cell(tot, bt, 1)} | {rs} |')
        md.append(f'### {title}\n' + '\n'.join(out))
    open(f'{W}/raw/tables_speed_rounds.md', 'w', encoding='utf-8').write('\n\n'.join(md) + '\n')
    print('raw/tables_speed_rounds.md')


if __name__ == '__main__':
    if sys.argv[1] == 'parse': parse_tables(); overview()
    elif sys.argv[1] == 'rounds': rounds_table(sys.argv[2:])
    else: speed_tables(sys.argv[2])
