"""L3 정답: law.go.kr 웹 본문 화면에서 — (가) 위임: 법률 조 N 을 「법 제N조」로 받는 시행령 조들, (나) 현행판 공포일·번호·시행일, (다) 시행령 별표 제목 목록, (라) 판례·해석례는 도구 답을 law.go.kr 에서 사건번호로 따로 확인."""
import sys, os, re, json, random, html
sys.path.insert(0, os.path.dirname(__file__)); import lawdb, lawgo
B = os.path.join(os.path.dirname(__file__), '..')
LAWS = ['의료법', '응급의료에 관한 법률', '감염병의 예방 및 관리에 관한 법률', '119구조ㆍ구급에 관한 법률', '약사법',
        '정신건강증진 및 정신질환자 복지서비스 지원에 관한 법률',  # 의료·응급 6
        '행정절차법', '공공기관의 정보공개에 관한 법률', '민원 처리에 관한 법률', '개인정보 보호법']  # 행정 4
rng = random.Random(1215); out = []
for law in LAWS:
    r = lawdb.resolve(law); a = lawdb.cur(law)
    sr = lawdb.resolve(law + ' 시행령'); sa = lawdb.cur(law + ' 시행령')
    deleg = {}
    for k, v in sa.items():
        for m in re.finditer(r'법\s*제(\d+)조(?:의(\d+))?', v):
            key = m.group(1) + ('의' + m.group(2) if m.group(2) else '')
            deleg.setdefault(key, set()).add(k)
    cands = sorted([k for k, v in a.items() if '대통령령으로 정하' in v and k in deleg], key=lambda x: [int(y) for y in x.split('의')])
    k = rng.choice(cands)
    page = lawgo.page(sr['lsiSeq'], sr['efYd'])
    annex = sorted(set(html.unescape(m.group(1)).strip() for m in re.finditer(r'\[(별표\s*[\d의]+)\]\s*([^<]*)<', page) for _ in [0]) )
    annex = sorted(set(re.sub(r'\s+', ' ', html.unescape(x)).strip() for x in re.findall(r'(\[별표\s*[\d의]+\][^<]*)<', page)))
    fine = [x for x in annex if '과태료' in x]
    jo = '제' + k.split('의')[0] + '조' + ('의' + k.split('의')[1] if '의' in k else '')
    out.append({'law': law, 'lsiSeq': r['lsiSeq'], '공포일': r['ancYd'], '공포번호': r['ancNo'], '시행일': r['efYd'],
                '위임_법률조': jo, '위임_시행령조': sorted(deleg[k], key=lambda x: [int(y) for y in x.split('의')]),
                '시행령': law + ' 시행령', '시행령_별표': annex, '과태료_별표': fine,
                '예정개정': [u['efYd'] for u in lawdb.upcoming(law)]})
json.dump(out, open(f'{B}/lists/L3_정답.json', 'w'), ensure_ascii=False, indent=1)
for o in out: print(o['law'], o['공포일'], o['시행일'], o['위임_법률조'], '→', o['위임_시행령조'], '| 별표', len(o['시행령_별표']), o['과태료_별표'][:1])
