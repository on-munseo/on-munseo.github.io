"""법령 이름 → 현행 lsiSeq/efYd (lists/현행목록_*.tsv, law.go.kr 웹 검색 화면에서 받은 것)"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__)); import lawgo
L = os.path.join(os.path.dirname(__file__), '..', 'lists')
TODAY = '20261215'
_best = {}
for name in ['법률', '대통령령']:
    for r in csv.DictReader(open(f'{L}/현행목록_{name}.tsv'), delimiter='\t'):
        if r['efYd'] > TODAY: continue
        b = _best.get(r['법령명'])
        if not b or r['efYd'] > b['efYd']: _best[r['법령명']] = r
def info(nm): return _best[nm]
def arts(nm):
    r = _best[nm]; return lawgo.articles(r['lsiSeq'], r['efYd'])
def upcoming(nm):
    out = []
    for name in ['법률', '대통령령']:
        for r in csv.DictReader(open(f'{L}/현행목록_{name}.tsv'), delimiter='\t'):
            if r['법령명'] == nm and r['efYd'] > TODAY: out.append(r)
    return out
import re, urllib.request, urllib.parse, json
_RC = os.path.join(os.path.dirname(__file__), '..', 'raw', 'lawgo_resolve.json')
_res = json.load(open(_RC)) if os.path.exists(_RC) else {}
def resolve(nm):
    """law.go.kr/법령/<이름> 사람용 화면이 지금 보여 주는 현행 판(lsiSeq·efYd)."""
    if nm in _res: return _res[nm]
    u = 'https://www.law.go.kr/' + urllib.parse.quote('법령') + '/' + urllib.parse.quote(nm.replace(' ', ''))
    t = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read().decode('utf-8', 'replace')
    g = lambda k: re.search(r'id="%s"[^>]*value="([^"]*)"' % k, t).group(1)
    r = {'lsiSeq': g('frm_lsiSeq'), 'efYd': g('frm_efYd'), 'ancYd': g('ancYd'), 'ancNo': g('ancNo'), 'lsNm': g('lsNm')}
    _res[nm] = r; json.dump(_res, open(_RC, 'w'), ensure_ascii=False, indent=1)
    return r
def cur(nm):
    r = resolve(nm); return lawgo.articles(r['lsiSeq'], r['efYd'])
