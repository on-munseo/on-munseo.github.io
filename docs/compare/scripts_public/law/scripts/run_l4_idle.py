"""L4 다시 재기(기계 한가할 때): L1 조문 조회를 다시 부름. On 근거는 앞 20개만 15초 간격(막힘 피함). raw/L4idle_<도구>.jsonl"""
import sys, os, json, threading
sys.path.insert(0, os.path.dirname(__file__)); import adapters
B = os.path.join(os.path.dirname(__file__), '..')
S = json.load(open(f'{B}/lists/L1_표본60.json'))
adapters.GAP['on'] = 15.0
def run(k):
    t = adapters.Tool(k); adapters.get_article(t, '민법', '제1조')
    with open(f'{B}/raw/L4idle_{k}.jsonl', 'w') as f:
        for s in (S[:20] if k == 'on' else S):
            r = adapters.get_article(t, s['law'], s['jo']); r.update({'id': s['id'], 'tool': k, 'load': os.getloadavg()[0]})
            f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
th = [threading.Thread(target=run, args=(k,)) for k in sys.argv[1].split(',')]
[x.start() for x in th]; [x.join() for x in th]
