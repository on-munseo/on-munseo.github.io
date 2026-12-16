"""L1 정답 채우기: 공개 목록(법령·조·판 번호) → law.go.kr 웹 본문에서 그 판의 조문을 받아 lists/L1_표본60.json 을 만든다."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); import lawgo
L = os.path.join(os.path.dirname(__file__), '..', 'lists')
out = json.load(open(f'{L}/L1_표본60_목록.json', encoding='utf-8'))
for o in out:
    k = o['jo'][1:].replace('조', '', 1)   # 제10조의5 → 10의5
    o['gt'] = lawgo.articles(o['lsiSeq'], o['efYd'])[k]
json.dump(out, open(f'{L}/L1_표본60.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('정답', len(out))
