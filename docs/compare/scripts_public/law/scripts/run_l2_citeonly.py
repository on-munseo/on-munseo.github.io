"""L2 보조: 문장 대신 인용 부분만(「」 떼고) 넣는다 — 문장을 못 읽는 도구(법망 verify)를 위한 두 번째 방식."""
import sys, os, json, csv, re
sys.path.insert(0, os.path.dirname(__file__)); import adapters
B = os.path.join(os.path.dirname(__file__), '..')
R = list(csv.DictReader(open(f'{B}/lists/L2_문장40.tsv'), delimiter='\t'))
def cite(s):
    m = re.match(r'「([^」]+)」 (제\d+조(?:의\d+)?(?:\([^)]*\))?(?:제\d+항)?(?:제\d+호)?)', s); return m.group(1) + ' ' + m.group(2)
k = sys.argv[1]; t = adapters.Tool(k)
with open(f'{B}/raw/L2cite_{k}.jsonl', 'w') as f:
    for r in R:
        o = adapters.check_citations(t, cite(r['문장'])); o.update({'id': r['id'], 'tool': k, 'input': cite(r['문장']), 'load': os.getloadavg()[0]})
        f.write(json.dumps(o, ensure_ascii=False) + '\n')
