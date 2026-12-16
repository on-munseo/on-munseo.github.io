"""L1 표본: 씨앗 1215. 법률 30·시행령 30. 법령을 무작위로 고르고, 그 법령의 (삭제 아닌) 조문 하나를 무작위로. 정답 = law.go.kr 웹 본문."""
import sys, os, random, json, csv
sys.path.insert(0, os.path.dirname(__file__)); import lawgo
L = os.path.join(os.path.dirname(__file__), '..', 'lists')
TODAY = '20261215'
def load(name, only_sihaeng):
    rows = list(csv.DictReader(open(f'{L}/현행목록_{name}.tsv'), delimiter='\t'))
    best = {}
    for r in rows:
        if r['efYd'] > TODAY: continue
        if only_sihaeng and not r['법령명'].endswith('시행령'): continue
        b = best.get(r['법령명'])
        if not b or r['efYd'] > b['efYd']: best[r['법령명']] = r
    return sorted(best.values(), key=lambda r: r['법령명'])
rng = random.Random(1215)
out = []
for name, sih in [('법률', False), ('대통령령', True)]:
    pool = load(name, sih); print(name, '모집단', len(pool), file=sys.stderr)
    rng.shuffle(pool); n = 0
    for r in pool:
        if n >= 30: break
        try: arts = lawgo.articles(r['lsiSeq'], r['efYd'])
        except Exception as e: print('fetch fail', r['법령명'], e, file=sys.stderr); continue
        keys = [k for k, v in arts.items() if not lawgo.norm(v).rstrip('.').endswith('삭제') and len(lawgo.norm(v)) > 25]
        if not keys: continue
        k = rng.choice(keys)
        g = arts[k]
        out.append({'id': f'L1-{len(out)+1:02d}', 'law': r['법령명'], 'kind': '법률' if name == '법률' else '시행령', 'jo': ('제' + k.split('의')[0] + '조' + ('의' + k.split('의')[1] if '의' in k else '')),
                    'lsiSeq': r['lsiSeq'], 'efYd': r['efYd'], 'ancNo': r['ancNo'], 'gt': g,
                    'has_hang_ho': bool(__import__('re').search(r'[①-⑳]|\n\d+\.', g))})
        n += 1
json.dump(out, open(f'{L}/L1_표본60.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), sum(o['has_hang_ho'] for o in out))
