"""L3: 법률 10개 × (가 위임·나 최근 개정·다 별표/서식·라 판례/해석례). 도구마다 그 일에 맞는 도구를 기본 인자로 부른다. raw/L3_<도구>.jsonl"""
import sys, os, json, threading
sys.path.insert(0, os.path.dirname(__file__)); import adapters
B = os.path.join(os.path.dirname(__file__), '..')
G = json.load(open(f'{B}/lists/L3_정답.json'))
def plan(k, o):
    law, jo = o['law'], o['위임_법률조']; bl = o['별표_과제']['법령']; fine = bool(o['과태료_별표'])
    if k == 'moleg':
        return [('가', 'get_three_tier_comparison', {'law_name': law, 'no': jo}),
                ('나', 'get_law_info', {'law_name': law}),
                ('다', 'get_attached_form', {'law_name': bl, **({'query': '과태료'} if fine else {})}),
                ('라', 'search_precedent', {'ref_law': f'{law} {jo}'})]
    if k == 'gomdori':
        return [('가', 'execute_tool', {'tool_name': 'get_three_tier', 'params': {'lawName': law, 'jo': jo}}),
                ('나', 'execute_tool', {'tool_name': 'get_law_info', 'params': {'lawName': law}}),
                ('다', 'get_annexes', {'lawName': bl, **({'query': '과태료'} if fine else {'knd': '2'})}),
                ('라', 'legal_analysis', {'mode': 'impact_map', 'lawName': law, 'jo': jo})]
    if k == 'beopmang':   # 위임·별표 전용 도구가 없어 검색으로 시도
        return [('가', 'law', {'action': 'search', 'q': f'{law} {jo} 대통령령 위임 시행령'}),
                ('나', 'law', {'action': 'search', 'q': f'{law} 최근 개정 공포일'}),
                ('다', 'law', {'action': 'search', 'q': f'{bl} 별표 ' + ('과태료의 부과기준' if fine else '서식')}),
                ('라', 'case', {'action': 'search', 'q': f'{law} {jo}'})]
    if k == 'on':
        med = law not in ('행정절차법', '공공기관의 정보공개에 관한 법률', '민원 처리에 관한 법률', '개인정보 보호법')
        if med:
            return [('가나라', 'med_article', {'law': law, 'jo': jo}),
                    ('다', 'med_annex', {'law': bl, **({'find': '과태료'} if fine else {})})]
        return [('가나', 'law_article', {'law': law, 'jo': jo}),
                ('다', 'law_article', {'law': bl})]   # 12-18 판(v0.99.41)부터: jo 없이 부르면 조문 목록 끝에 별표·서식 목록(그 전 판에는 이 일을 하는 기본 층 도구가 없어 부르지 않음)
def run(k):
    t = adapters.Tool(k)
    with open(f'{B}/raw/L3_{k}.jsonl', 'w') as f:
        for o in G:
            for task, name, args in plan(k, o):
                try: r = t.call(name, args)
                except Exception as e: r = {'text': '', 'sec': None, 'isError': True, 'exc': repr(e)}
                r.update({'law': o['law'], 'task': task, 'tool': k, 'load': os.getloadavg()[0]})
                f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
if __name__ == '__main__':
  tools = sys.argv[1].split(',')
  th = [threading.Thread(target=run, args=(k,)) for k in tools]
  [x.start() for x in th]; [x.join() for x in th]
