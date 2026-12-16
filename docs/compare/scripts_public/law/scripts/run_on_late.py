"""On 근거 막힘이 풀렸을 때만: L2 는 문장 40개를 번호 붙여 한 번에(law_check_citations 최대 40개), L3 는 16번을 15초 간격으로."""
import sys, os, json, csv, time
sys.path.insert(0, os.path.dirname(__file__)); import adapters, run_l3
B = os.path.join(os.path.dirname(__file__), '..')
adapters.GAP['on'] = 15.0
t = adapters.Tool('on')
R = list(csv.DictReader(open(f'{B}/lists/L2_문장40.tsv'), delimiter='\t'))
text = '\n'.join(f'{i+1}. {r["문장"]}' for i, r in enumerate(R))
o = adapters.check_citations(t, text); o.update({'id': 'L2-batch40', 'tool': 'on', 'load': os.getloadavg()[0]})
open(f'{B}/raw/L2batch_on.json', 'w').write(json.dumps(o, ensure_ascii=False, indent=1))
print(o['sec'], o['isError'], o['text'][:300])
if '멈췄습니다' in o['text']: sys.exit('still blocked')
with open(f'{B}/raw/L3_on.jsonl', 'w') as f:
    for g in run_l3.G:
        for task, name, args in run_l3.plan('on', g):
            r = t.call(name, args); r.update({'law': g['law'], 'task': task, 'tool': 'on', 'load': os.getloadavg()[0]})
            f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
            if '멈췄습니다' in r['text']: sys.exit('blocked again')
