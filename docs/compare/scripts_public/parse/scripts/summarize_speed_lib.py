"""속도 요약과 실패 까닭 대본이 함께 쓰는 「빈 결과」 판정."""
import os, re, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = re.compile(r'Unsupported|지원하지 않|not supported|^Error:|HWP 5\.0\(OLE\) 형식이 아닙니다', re.I)


sys.path.insert(0, f'{W}/scripts')
from parse_out import strip_preamble


def empty_out(tool, i):
    """빈 결과: 안내 줄·HTML 태그·스타일·그림 링크를 뗀 뒤 글자(한글·영문·숫자)가 20자 미만, 또는 「지원 안 함·Error:」 글만.
    (영어 보도자료가 있어 한글만 세지 않는다. 도구가 붙이는 안내 줄은 세지 않는다.)"""
    p = f'{W}/raw/out/{tool}/{i}.txt'
    if not os.path.exists(p): return True
    s = open(p, encoding='utf-8', errors='replace').read()
    if len(s) < 400 and BAD.search(s.strip()): return True
    s = strip_preamble(s)
    s = re.sub(r'(?is)<(style|script)[^>]*>.*?</\1>', ' ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', s)
    return len(re.findall(r'[가-힣A-Za-z0-9]', s)) < 20


