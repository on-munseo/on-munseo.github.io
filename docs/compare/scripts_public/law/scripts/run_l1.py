"""L1: 표본 60 조문을 도구마다 한 번씩 조회. 결과 raw/L1_<도구>.jsonl"""
import sys, os, json, time, threading
sys.path.insert(0, os.path.dirname(__file__)); import adapters
B = os.path.join(os.path.dirname(__file__), '..')
S = json.load(open(f'{B}/lists/L1_표본60.json'))
def run(k):
    t = adapters.Tool(k)
    adapters.get_article(t, '민법', '제1조')  # 데우기 1번(점수 안 셈)
    with open(f'{B}/raw/L1_{k}.jsonl', 'w') as f:
        for s in S:
            try: r = adapters.get_article(t, s['law'], s['jo'])
            except Exception as e: r = {'text': '', 'sec': None, 'isError': True, 'exc': repr(e)}
            r.update({'id': s['id'], 'tool': k, 'load': os.getloadavg()[0]})
            f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
tools = sys.argv[1].split(',')
th = [threading.Thread(target=run, args=(k,)) for k in tools]
[x.start() for x in th]; [x.join() for x in th]
print('done', tools)
