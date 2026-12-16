"""도구별 부르는 법(공개 최신판 기본 설정, 열쇠 없이). 모든 호출은 mcpc 로 raw/http_log.jsonl 에 남는다."""
import re, time, threading
from mcpc import MCP
URLS = {'on': 'https://onmunseo.kr/mcp/law', 'moleg': 'https://www.law.go.kr/lawmcp',
        'gomdori': 'https://mcp.gomdori.app/law', 'beopmang': 'https://api.beopmang.org/mcp'}
NAMES = {'on': 'On 근거', 'moleg': '법제처 공식 MCP', 'gomdori': 'chrisryugj/korean-law-mcp(공개 서버)', 'beopmang': '법망(beopmang)'}
GAP = {'on': 3.2, 'moleg': 1.0, 'gomdori': 1.0, 'beopmang': 1.0}   # On: 1분 20번 이하
class Tool:
    def __init__(self, key):
        self.key = key; self.m = MCP(URLS[key], key); self.m.init(); self.last = 0
    def call(self, name, args):
        w = GAP[self.key] - (time.time() - self.last)
        if w > 0: time.sleep(w)
        r = self.m.call(name, args); self.last = time.time()
        if r['isError'] and ('session' in r['text'].lower() or '404' in r['text']) and self.key != 'on':
            self.m = MCP(URLS[self.key], self.key); self.m.init(); r = self.m.call(name, args)
        r['req'] = {'tool': name, 'args': args}
        return r
def split_jo(jo):
    m = re.match(r'제(\d+)조(?:의(\d+))?', jo); return int(m.group(1)), m.group(2)
def get_article(t, law, jo):
    no, br = split_jo(jo)
    if t.key == 'on': return t.call('law_article', {'law': law, 'jo': jo})
    if t.key == 'moleg':
        a = {'law_name': law, 'no': no}
        if br: a['branch'] = br
        return t.call('get_article', a)
    if t.key == 'gomdori': return t.call('get_law_text', {'lawName': law, 'jo': jo})
    if t.key == 'beopmang': return t.call('law', {'action': 'get', 'law': law, 'article': f'{no}-{br}' if br else str(no)})
def check_citations(t, text):
    if t.key == 'on': return t.call('law_check_citations', {'text': text})
    if t.key == 'moleg': return t.call('verify_citations', {'text': text})
    if t.key == 'gomdori': return t.call('legal_analysis', {'mode': 'verify_citations', 'text': text})
    if t.key == 'beopmang': return t.call('verify', {'q': text})
