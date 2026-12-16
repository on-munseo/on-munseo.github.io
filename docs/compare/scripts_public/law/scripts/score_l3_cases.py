"""L3-라 확인: 도구가 준 판례·해석례 앞 3건을 law.go.kr 웹 화면(판례 precInfoR·해석례 expcInfoR)에서 열어,
그 법 그 조(제N조, 가지 조 구분)를 참조하는지 본다. 결과 raw/L3_cases_check.json"""
import sys, os, json, re, html, time, urllib.request, urllib.parse
B = os.path.join(os.path.dirname(__file__), '..')
G = {o['law']: o for o in json.load(open(f'{B}/lists/L3_정답.json'))}
CACHE = f'{B}/raw/lawgo_cases'; os.makedirs(CACHE, exist_ok=True)
def fetch(url, data=None, key=None):
    fn = f'{CACHE}/{key}.html' if key else None
    if fn and os.path.exists(fn): return open(fn).read()
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers={'User-Agent': 'Mozilla/5.0'})
    t = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace'); time.sleep(0.8)
    if fn: open(fn, 'w').write(t)
    return t
def txt(h): return re.sub(r'\s+', '', html.unescape(re.sub(r'<[^>]+>', ' ', h)))
def prec_by_seq(seq): return txt(fetch('https://www.law.go.kr/LSW/precInfoR.do', {'precSeq': seq, 'mode': '0'}, 'p' + seq))
def prec_by_no(no):
    t = fetch('https://www.law.go.kr/LSW/precSc.do?menuId=7&subMenuId=47&tabMenuId=213&query=' + urllib.parse.quote(no), None, 'q' + no)
    i = t.find('precView('); 
    seqs = re.findall(r"precView\('(\d+)'", t)
    for s in seqs[:3]:
        x = prec_by_seq(s)
        if no in x: return x
    return None
def expc(seq): return txt(fetch('https://www.law.go.kr/LSW/expcInfoR.do', {'expcSeq': seq}, 'e' + seq))
def cites(text, law, jo):
    ln = re.sub(r'\s', '', law).replace('ㆍ', '·'); text = text.replace('ㆍ', '·')
    short = {'감염병의예방및관리에관한법률': '감염병예방법', '응급의료에관한법률': '응급의료법', '공공기관의정보공개에관한법률': '정보공개법',
             '정신건강증진및정신질환자복지서비스지원에관한법률': '정신건강복지법', '민원처리에관한법률': '민원처리법', '119구조·구급에관한법률': '119구조·구급법'}.get(ln)
    j = re.escape(jo) + r'(?!의\d)'
    for n in [ln, short] if short else [ln]:
        # 법 이름 바로 뒤(괄호 설명 80자까지 허용)에 이어지는 조 목록(「제33조제2항,제36조,제40조」처럼 쉼표로 이어진 것)에 그 조가 있어야 함.
        # 앞 글자가 한글이면(예: 국민의료법) 다른 법으로 봄(단 '구' 는 허용)
        for m in re.finditer(r'(?:(?<![가-힣])|(?<=구))' + re.escape(n) + r'」?(?:\([^()]{0,80}\))?((?:제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호)?(?:[,ㆍ·및]|와|과)?)+)', text):
            if re.search(r'제' + re.escape(jo[1:]) + r'(?!의\d)', m.group(1)): return True
    return False
def items(k, r):
    t = r['text']
    if k == 'moleg':
        try: return [('prec', x['prec_id'], x['사건번호']) for x in json.loads(t).get('결과', [])][:3]
        except Exception: return []
    if k == 'beopmang':
        try: return [('precno', x['case_no'], x['case_no']) for x in json.loads(t)['data']['results']][:3]
        except Exception: return []
    if k == 'gomdori':
        out = []
        sec = re.split(r'(대법원 판례|헌재 결정례|법령해석례|행정심판례|자치법규)', t)
        cur = None
        for s in sec:
            if s in ('대법원 판례', '헌재 결정례', '법령해석례', '행정심판례', '자치법규'): cur = s; continue
            if cur in ('대법원 판례', '법령해석례'):
                for m in re.finditer(r'\[(\d+)\]', s): out.append(('prec' if cur == '대법원 판례' else 'expc', m.group(1), m.group(1)))
        return out[:3]
    if k == 'on':   # 「· [판례] … (id N)」「· [해석례] … (id N)」 — id 는 law.go.kr 판례·해석례 일련번호
        return [('prec' if m.group(1) == '판례' else 'expc', m.group(2), m.group(2)) for m in re.finditer(r'\[(판례|해석례)\][^\n]*?\(id (\d+)\)', t)][:3]
res = {}
for k in sys.argv[1].split(','):
    for l in open(f'{B}/raw/L3_{k}.jsonl'):
        r = json.loads(l)
        if '라' not in r['task']: continue
        o = G[r['law']]; jo = o['위임_법률조']; chk = []
        for kind, idv, label in items(k, r):
            try:
                if kind == 'prec': x = prec_by_seq(idv)
                elif kind == 'precno': x = prec_by_no(idv)
                elif kind == 'expc': x = expc(idv)
                else: x = None
            except Exception as e: x = None
            chk.append({'id': label, 'lawgo': x is not None, 'cites': (cites(x, r['law'], jo) if x else None)})
        v = '안 됨(0건)' if not chk else ('됨' if any(c['cites'] for c in chk) else '일부(관련 확인 못 함)')
        res[f'{k}|{r["law"]}'] = {'판정': v, '확인': chk}
        print(k, r['law'][:10], jo, v, [(c['id'], c['cites']) for c in chk])
old = json.load(open(f'{B}/raw/L3_cases_check.json')) if os.path.exists(f'{B}/raw/L3_cases_check.json') else {}
old.update(res); json.dump(old, open(f'{B}/raw/L3_cases_check.json', 'w'), ensure_ascii=False, indent=1)
