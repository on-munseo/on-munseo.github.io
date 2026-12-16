"""law.go.kr 사람용 웹 화면(lsInfoR.do = lsInfoP 화면 본문)에서 조문 글을 꺼낸다. 어느 MCP 도구도 거치지 않음."""
import re, html, urllib.request, urllib.parse, time, os, json
CACHE = os.path.join(os.path.dirname(__file__), '..', 'raw', 'lawgo_html')
os.makedirs(CACHE, exist_ok=True)
def page(lsiSeq, efYd):
    fn = f'{CACHE}/{lsiSeq}_{efYd}.html'
    if os.path.exists(fn): return open(fn).read()
    data = urllib.parse.urlencode({'lsiSeq': lsiSeq, 'efYd': efYd, 'chrClsCd': '010202', 'urlMode': 'lsInfoP', 'viewCls': 'lsInfoP', 'ancYnChk': '0'}).encode()
    req = urllib.request.Request('https://www.law.go.kr/LSW/lsInfoR.do', data=data, headers={'User-Agent': 'Mozilla/5.0'})
    t = urllib.request.urlopen(req, timeout=90).read().decode('utf-8', 'replace')
    open(fn, 'w').write(t); time.sleep(1)
    return t
def to_text(h):
    h = re.sub(r'<script.*?</script>', '', h, flags=re.S)
    h = re.sub(r'<(p|br|div|li)[^>]*>', '\n', h)
    h = re.sub(r'<[^>]+>', '', h)
    h = html.unescape(h)
    lines = [re.sub(r'[ \t ]+', ' ', l).strip() for l in h.split('\n')]
    return '\n'.join(l for l in lines if l)
def articles(lsiSeq, efYd):
    """조 번호 키 '33' / '33의2' → 조문 글(제목 줄 포함). 본문(부칙 앞)만."""
    t = page(lsiSeq, efYd)
    # 부칙 이후 잘라냄
    cut = re.search(r'<a name="(?:arDiv|AR|Ar)[^"]*"|class="[^"]*ar_tit|>\s*부칙\s*<', t)
    parts = re.split(r'<a name="J(\d+):(\d+)" id="J\d+:\d+"></a>', t)
    out = {}
    for i in range(1, len(parts) - 2, 3):
        no, br, body = parts[i], parts[i+1], parts[i+2]
        m = re.search(r'<div class="lawcon">(.*?)</div>', body, re.S)
        if not m: continue
        key = no + ('의' + br if br != '0' else '')
        if key in out: continue  # 부칙의 같은 번호는 버림(앞 것이 본문)
        out[key] = to_text(m.group(1))
    return out
ANNOT = re.compile(r'<(?:개정|신설|삭제|타법개정|전문개정|본조신설)[^<>]*>|\[\d{4}\. ?\d+\. ?\d+\.[^\]]*\]|\[(?:본조신설|전문개정|제목개정|종전|시행일|본조제목개정|헌법불합치|단순위헌|한정위헌|한정합헌|위헌)[^\]]*\]|［[^］]*］|\[[^\[\]]*(?:이동|신설|개정|삭제|시행|유효기간)[^\[\]]*\]')
def norm(s):
    s = ANNOT.sub('', s)
    s = re.sub(r'[\s 　]+', '', s)
    s = s.replace('ㆍ', '·').replace('‧', '·').replace('∙', '·').replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'")
    return s
