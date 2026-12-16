"""L2: 문장 40개를 한 문장씩 인용 확인 도구에 넣는다. raw/L2_<도구>.jsonl"""
import sys, os, json, csv, threading
sys.path.insert(0, os.path.dirname(__file__)); import adapters
B = os.path.join(os.path.dirname(__file__), '..')
R = list(csv.DictReader(open(f'{B}/lists/L2_문장40.tsv'), delimiter='\t'))
def run(k):
    t = adapters.Tool(k)
    adapters.check_citations(t, '「민법」 제1조에 따릅니다.')  # 데우기
    with open(f'{B}/raw/L2_{k}.jsonl', 'w') as f:
        for r in R:
            try: o = adapters.check_citations(t, r['문장'])
            except Exception as e: o = {'text': '', 'sec': None, 'isError': True, 'exc': repr(e)}
            o.update({'id': r['id'], 'tool': k, 'load': os.getloadavg()[0]})
            f.write(json.dumps(o, ensure_ascii=False) + '\n'); f.flush()
tools = sys.argv[1].split(',')
th = [threading.Thread(target=run, args=(k,)) for k in tools]
[x.start() for x in th]; [x.join() for x in th]
