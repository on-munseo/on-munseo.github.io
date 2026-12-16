"""L2 묶음 방식: 문장 40개를 번호 붙여 한 글로 한 번에 넣음(On 근거와 같은 조건 비교용). raw/L2batch_<도구>.json"""
import sys, os, json, csv
sys.path.insert(0, os.path.dirname(__file__)); import adapters
B = os.path.join(os.path.dirname(__file__), '..')
R = list(csv.DictReader(open(f'{B}/lists/L2_문장40.tsv'), delimiter='\t'))
text = '\n'.join(f'{i+1}. {r["문장"]}' for i, r in enumerate(R))
for k in sys.argv[1].split(','):
    t = adapters.Tool(k); o = adapters.check_citations(t, text); o.update({'id': 'L2-batch40', 'tool': k, 'load': os.getloadavg()[0]})
    open(f'{B}/raw/L2batch_{k}.json', 'w').write(json.dumps(o, ensure_ascii=False, indent=1)); print(k, o['sec'], o['isError'], len(o['text']))
