"""law.go.kr 웹 「법령 검색」 화면(현행만 efCheck=Y)에서 법률(AA1)·대통령령(AB1) 목록을 받는다. 출력: lists/현행목록_{법률,대통령령}.tsv"""
import re, html, time, urllib.request, sys, os
OUT = os.path.join(os.path.dirname(__file__), '..', 'lists')
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
ROW = re.compile(r"lawInfoPop\('(\d+)','(\d+)','(\d+)', '(\d+)'[^>]*>\s*(.*?)\s*</a>.*?<td class=\"2\"><p>(.*?)</p>", re.S)
for cls, name in [('AA1', '법률'), ('AB1', '대통령령')]:
    rows = {}; pg = 1
    while True:
        t = get(f"https://www.law.go.kr/LSW/lsSc.do?menuId=1&subMenuId=15&tabMenuId=81&tabMenuIdx=1&outmax=150&pg={pg}&selSort=10asc&efCheck=Y&lsCls={cls}")
        i = t.find('<!-- lsScListR -->'); t2 = t[i:]
        found = ROW.findall(t2)
        new = 0
        for seq, ancYd, ancNo, efYd, nm, kind in found:
            nm = html.unescape(re.sub(r'<[^>]+>', '', nm)).strip()
            if seq not in rows: rows[seq] = (seq, ancYd, ancNo, efYd, nm, kind); new += 1
        print(name, pg, len(found), new, file=sys.stderr)
        if not found or new == 0: break
        pg += 1; time.sleep(1)
    with open(f'{OUT}/현행목록_{name}.tsv', 'w') as f:
        f.write('lsiSeq\tancYd\tancNo\tefYd\t법령명\t종류\n')
        for r in rows.values(): f.write('\t'.join(r) + '\n')
    print(name, len(rows))
