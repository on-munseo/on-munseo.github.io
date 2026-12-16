"""L1 채점: 정답(law.go.kr 웹 본문)의 조 머리(제N조(제목)) 뒤 본문을 공백·줄바꿈·개정표시 빼고 맞대어, 정답 글자 중 도구 글에 같은 차례로 나온 비율(일치율)."""
import sys, os, json, re, difflib, statistics
sys.path.insert(0, os.path.dirname(__file__)); import lawgo
B = os.path.join(os.path.dirname(__file__), '..')
S = {s['id']: s for s in json.load(open(f'{B}/lists/L1_표본60.json'))}
def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from strings(v)
    elif isinstance(x, list):
        for v in x: yield from strings(v)
def tool_text(t):
    try: return '\n'.join(strings(json.loads(t)))
    except Exception: return t
def body(gt):
    return re.sub(r'^제\d+조(?:의\d+)?\s*(?:\([^)]*\)|\[[^\]]*\])?', '', gt.strip(), count=1)
def score(gt, out):
    g = lawgo.norm(body(gt)); o = lawgo.norm(tool_text(out))
    if not g: return 1.0
    sm = difflib.SequenceMatcher(None, g, o, autojunk=False)
    return sum(b.size for b in sm.get_matching_blocks()) / len(g)
if __name__ == '__main__':
    res = {}
    for k in sys.argv[1].split(','):
        rows = [json.loads(l) for l in open(f'{B}/raw/L1_{k}.jsonl')]
        sc = []
        for r in rows:
            s = score(S[r['id']]['gt'], r['text']) if not r['isError'] else 0.0
            r['score'] = round(s, 4); sc.append(r)
        json.dump([{'id': r['id'], 'score': r['score'], 'isError': r['isError'], 'sec': r['sec']} for r in sc], open(f'{B}/raw/L1_score_{k}.json', 'w'), ensure_ascii=False, indent=0)
        v = [r['score'] for r in sc]
        print(k, '평균 %.4f' % statistics.mean(v), '완전(≥0.999)', sum(x >= 0.999 for x in v), '0.9미만', [(r['id'], r['score']) for r in sc if r['score'] < 0.999])
