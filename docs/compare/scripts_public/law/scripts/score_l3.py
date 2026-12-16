"""L3 자동 채점(가·나·다). 라(판례·해석례)는 score_l3_cases.py 로 law.go.kr 에서 따로 확인."""
import sys, os, json, re
B = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.dirname(__file__)); import lawgo
G = {o['law']: o for o in json.load(open(f'{B}/lists/L3_정답.json'))}
def jolabel(k): return '제' + k.split('의')[0] + '조' + ('의' + k.split('의')[1] if '의' in k else '')
def dates(d):  # 20260609 → 여러 표기
    y, m, dd = d[:4], int(d[4:6]), int(d[6:])
    return [d, f'{y}-{m:02d}-{dd:02d}', f'{y}.{m}.{dd}', f'{y}. {m}. {dd}', f'{y}.{m:02d}.{dd:02d}', f'{y}년 {m}월 {dd}일']
def judge(task, o, text):
    t = text.replace('\\n', '\n'); tn = re.sub(r'\s', '', t)
    if task == '가':
        hit = [k for k in o['위임_시행령조'] if re.search(re.escape(jolabel(k)) + r'(?![의\d])', tn) and '시행령' in tn]
        return ('됨' if hit else '안 됨'), hit
    if task == '나':
        ok = any(x.replace(' ', '') in tn for x in dates(o['공포일']))
        return ('됨' if ok else '안 됨'), o['공포일']
    if task == '다':
        gts = o['별표_과제']['정답']; hit = []
        for g in gts:
            m = re.match(r'\[(별표|별지)\s*([^\]]*)\]\s*(.*)', g); title = re.sub(r'\(.*?\)$', '', m.group(3)).strip()
            if lawgo.norm(title) and lawgo.norm(title) in lawgo.norm(t): hit.append(g)
        return ('됨' if hit else '안 됨'), hit[:2]
if __name__ == '__main__':
    out = {}
    for k in sys.argv[1].split(','):
        rows = [json.loads(l) for l in open(f'{B}/raw/L3_{k}.jsonl')]
        res = {}
        for r in rows:
            for task in r['task']:
                if task == '라': continue
                prev = res.get((r['law'], task))
                v = judge(task, G[r['law']], r['text']) if not r['isError'] else ('안 됨', 'error')
                if not prev or (prev[0] != '됨' and v[0] == '됨'): res[(r['law'], task)] = v
        for task in '가나다':
            got = [(law, res.get((law, task), ('안 함',))[0]) for law in G]
            print(k, task, sum(1 for _, v in got if v == '됨'), '/10', [law[:6] + ':' + v for law, v in got if v != '됨'])
        out[k] = {f'{a}|{b}': v for (a, b), v in res.items()}
    json.dump(out, open(f'{B}/raw/L3_score_auto_{"_".join(sys.argv[1].split(","))}.json', 'w'), ensure_ascii=False, indent=1)
