# 「한눈에 보기」 표와 「On 문서가 앞선 곳/뒤진 곳/비슷한 곳」 판정을 만든다.
# 값은 아래 출처 파일의 결과 표에서 손으로 옮겨 적은 것(숫자를 새로 재지 않음). 판정 규칙은 맨 아래 judge().
# 「다음 판」 줄은 내지 않는다. 기능(T8) 정보는 benchmark 문서의 「기능과 설치」 절에 따로 있다.
# 쓰는 법: python3 -I scripts/overview.py
import json, sys

TOOLS = ["on", "kordoc", "treesoop", "airmang", "dayoooun", "flamingo", "pyhwpx", "claw", "jkf87s", "imsebeom", "jkf87m"]
NAMES = {"on": "On 문서", "kordoc": "kordoc 4.25.87", "treesoop": "treesoop hwp-mcp 0.3.0",
         "airmang": "hwpx-mcp-server(airmang) 8.3.1", "dayoooun": "dayoooun hwpx-mcp 0.3.7",
         "flamingo": "flamingo hwpx-mcp 0.5.6", "pyhwpx": "python-hwpx 7.3.1", "claw": "claw-hwp 스킬",
         "jkf87s": "jkf87 hwpx-skill", "imsebeom": "imsebeom hwpx-skills", "jkf87m": "jkf87 hwp-mcp"}
LAW = ["on", "moleg", "gomdori", "beopmang"]
LAWN = {"on": "On 근거", "moleg": "법제처 공식 MCP", "gomdori": "chrisryugj korean-law-mcp", "beopmang": "법망"}

N = None  # 기능 없음·측정 대상 아님
X = "기능 없음"; TS = "표 구조 없음"; W = "윈도우+한글 필요"
NI = "기본 설치로 못 읽음(`[ingest]`는 안 잼)"  # hwpx-mcp-server(airmang) 기본 설치의 P7·P8
# 잰 값 뒤에 붙이는 까닭(판정에는 숫자만 씀). (항목 앞머리, 도구) → 덧붙일 글
NOTE = {("T1 ", "jkf87m"): "(HWPX 못 읽음)",
        ("T2 ", "dayoooun"): "(HWP 못 읽음 · 빈 결과)", ("T2 ", "flamingo"): "(HWP 못 읽음 · 빈 결과)",
        ("T2 ", "jkf87s"): "(HWP 못 읽음 · HWPX로 바꾸는 방법은 안 잼)", ("T2 ", "imsebeom"): "(HWP 못 읽음)",
        ("T7 ", "treesoop"): "(못 읽음)", ("T7 ", "airmang"): "(기본 설치로 못 읽음) · `[ingest]` 추가 설치 74.8", ("T7 ", "claw"): "(못 읽음)"}
# (구역, 항목, 출처, 방향 hi/lo, 단위 pct/cnt20/cnt10/sec/mb, 판정에 셈?, 값들)
R = [
 ("읽기", "T1 HWPX 읽기 한글 음절 F1(%) · 288개", "1단계 T1", "hi", "pct", True,
  [96.0, 98.5, 98.0, 99.7, 79.7, 79.8, 99.7, 98.6, 79.6, 99.7, 1.8]),
 ("읽기", "T2 HWP 읽기 F1(%) · 190개", "1단계 T2", "hi", "pct", True,
  [97.3, 98.7, 98.3, 99.7, 0.0, 0.0, 99.7, 99.4, 0.0, 0.0, 91.7]),
 ("읽기", "T3 표 행·열 모양 맞음(%, 기본 읽기) · 2,365표", "1단계 T3", "hi", "pct", True,
  [57.7, 41.8, 95.5, 96.7, TS, TS, TS, TS, TS, TS, X]),
 ("읽기", "T7 PDF·워드·엑셀·PPT 넷 평균 F1(%) · 형식당 20개", "1단계 T7", "hi", "pct", True,
  [97.2, 97.1, 1.2, 0.0, "안 잼", "안 잼", "안 잼", 0.0, "안 잼", "안 잼", "안 잼"]),
 ("파싱 세부", "P1 개요 문단을 # 제목으로(%) · 42개", "파싱 세부 P1", "hi", "pct", True,
  [0.0, 90.5, 100.0, 78.6, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, X]),
 ("파싱 세부", "P1 # 제목 줄 가운데 원문 제목(%) — 참고", "파싱 세부 P1", "hi", "pct", False,
  [25.3, 30.9, 100.0, 73.1, "—", "—", "—", "—", "—", "—", X]),
 ("파싱 세부", "P2 자동 글머리·번호 표지 맞음(%) · 768개", "파싱 세부 P2", "hi", "pct", True,
  [99.3, 99.6, 0.0, 95.4, 0.0, 0.0, 0.3, 0.3, 0.3, 0.0, X]),
 ("파싱 세부", "P3 자료 표 칸 위치 맞음(%) · 807표", "파싱 세부 P3", "hi", "pct", True,
  [30.7, 29.5, 98.4, 99.9, 58.3, 58.3, TS, 58.9, TS, TS, X]),
 ("파싱 세부", "P3 자료 표 합친 칸 맞음(%) — 참고", "파싱 세부 P3", "hi", "pct", False,
  [46.6, 31.2, 0.0, 99.9, 0.0, 0.0, TS, 0.0, TS, TS, X]),
 ("파싱 세부", "P4 각주가 나오고 본문 문장을 안 끊음(%) · 59개", "파싱 세부 P4", "hi", "pct", True,
  [98.3, 98.3, 84.7, 98.3, 5.1, 5.1, 5.1, 49.1, 98.3, 50.9, X]),
 ("파싱 세부", "P4 각주를 따로 냄(%) — 참고", "파싱 세부 P4", "hi", "pct", False,
  [22.0, 25.4, 84.7, 98.3, 5.1, 5.1, 5.1, 18.6, 98.3, 47.5, X]),
 ("파싱 세부", "P5 그림 자리 표시(문서 %) · 153개", "파싱 세부 P5", "hi", "pct", True,
  [98.0, 100.0, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, X]),
 ("파싱 세부", "P5 글상자 글 나옴(문단 %) · 430개", "파싱 세부 P5", "hi", "pct", True,
  [95.8, 100.0, 24.9, 98.4, 81.9, 81.9, 98.4, 100.0, 98.4, 83.3, X]),
 ("파싱 세부", "P5 수식 나옴(%) · 21개", "파싱 세부 P5", "hi", "pct", True,
  [100.0, 23.8, 23.8, 23.8, 4.8, 4.8, 4.8, 4.8, 4.8, 4.8, X]),
 ("파싱 세부", "P6 원문 차례 지킴(조각 %) · 19,660개", "파싱 세부 P6", "hi", "pct", True,
  [97.7, 96.4, 94.6, 97.0, 94.8, 94.5, 98.1, 99.8, 98.1, 79.7, X]),
 ("파싱 세부", "P7 PDF 한글 음절 F1(%) · 50개", "파싱 세부 P7", "hi", "pct", True,
  [99.1, 98.7, X, NI, X, X, X, X, X, X, X]),
 ("파싱 세부", "P7 PDF 표 칸 재현율(%) — 참고", "파싱 세부 P7", "hi", "pct", False,
  [98.6, 98.5, X, NI, X, X, X, X, X, X, X]),
 ("파싱 세부", "P8 워드 음절 재현율(문서 평균 %) · 20개", "파싱 세부 P8", "hi", "pct", True,
  [95.0, 95.0, X, NI, X, X, X, X, X, X, X]),
 ("파싱 세부", "P8 워드 제목 스타일을 #(%) — 참고", "파싱 세부 P8", "hi", "pct", False,
  [0.0, 82.2, X, NI, X, X, X, X, X, X, X]),
 ("파싱 세부", "P8 엑셀 음절 재현율(문서 평균 %) · 20개", "파싱 세부 P8", "hi", "pct", True,
  [90.0, 73.2, X, NI, X, X, X, X, X, X, X]),
 ("파싱 세부", "P8 파워포인트 음절 재현율(문서 평균 %) · 20개", "파싱 세부 P8", "hi", "pct", True,
  [95.0, 96.1, X, NI, X, X, X, X, X, X, X]),
 ("만들기·고치기·채우기", "T4 만들기 점수(%) · 원고 10개", "1단계 T4", "hi", "pct", True,
  [100.0, 100.0, 50.0, 99.8, 92.0, 100.0, 100.0, 100.0, 100.0, 100.0, W]),
 ("만들기·고치기·채우기", "T5 고치기 모두 맞음 · 20개", "1단계 T5", "hi", "cnt20", True,
  [19, 19, 3, 20, 3, 3, 3, 19, 20, 3, W]),
 ("만들기·고치기·채우기", "T6 서식 채우기 모두 맞음 · 10개", "1단계 T6", "hi", "cnt10", True,
  [10, 10, X, 10, 7, 9, X, 10, 5, X, W]),
 ("속도·메모리(M3 Pro)", "HWPX 문서당 가운데 시간(초) · 300개×3회", "속도", "lo", "sec", True,
  [0.016, 0.013, 0.005, 0.104, 0.021, 0.022, 0.006, 0.070, 0.160, 0.042, X]),
 ("속도·메모리(M3 Pro)", "HWP 문서당 가운데 시간(초) · 194개×3회", "속도", "lo", "sec", True,
  [0.012, 0.006, 0.003, 0.066, X, X, 0.029, 0.144, X, X, 0.004]),
 ("속도·메모리(M3 Pro)", "최대 메모리 RSS(MB, HWPX)", "속도", "lo", "mb", True,
  [995, 779, 576, 1156, 1446, 2163, 588, 136, 207, 114, X]),
 ("속도·메모리(M3 Pro)", "읽기 실패 HWPX 300 / HWP 194 — 참고", "속도", "lo", "txt", False,
  ["2 / 6", "0 / 0", "0 / 0", "0 / 4", "0 / 못 읽음", "0 / 못 읽음", "0 / 4", "0 / 0", "0 / 못 읽음", "0 / 못 읽음", "못 읽음 / 시간 넘김 17"]),

 # 기능(T8) 참고 줄 다섯 개(claude.ai 설치 없이·한글 프로그램 필요·개인정보 가리기·법령 확인·라이선스와 별)는
 # 이 표에서 뺐다(benchmark 문서의 「기능과 설치」 표에 있다). 판정에 세지 않던 줄이라 판정은 그대로다.
]
# 법령: 겨룬 도구가 다름(On 근거·법제처·chrisryugj·법망)
L = [
 ("L1 조문 원문 완전 일치 · 60개", "법령 L1", "hi", "cnt60", True, [59, 60, 60, 49]),
 ("L2 틀린 인용 잡음 · 20개(도구마다 가장 좋은 넣는 방식)", "법령 L2", "hi", "cnt20", True, [20, 15, 20, 11]),
 ("L2 맞는 인용 오탐 · 20개 — 참고", "법령 L2", "lo", "txt", False, ["0", "0", "0", "0(인용만) · 20(문장째)"]),
 ("L3 위임·개정 공포일·별표 · 30칸", "법령 L3", "hi", "cnt30", True, [12, 30, 30, 0]),
 ("L3 판례·해석례 관련 확인된 법률 · 10개", "법령 L3", "hi", "cnt10", True, [2, 0, 2, 0]),
 ("L4 응답 가운데 시간(초, 한가할 때)", "법령 L4", "lo", "sec", True, [0.048, 0.593, 0.542, 0.769]),
 ("L4 막힘(손님 한도) 횟수", "법령 L4", "lo", "cnt", True, [1, 0, 0, 0]),
]
DEN = {"cnt20": 20, "cnt10": 10, "cnt30": 30, "cnt60": 60}

def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
def fmt(v, unit):
    if not num(v): return str(v)
    if unit == "pct": return f"{v:.1f}"
    if unit in DEN: return f"{v}/{DEN[unit]}"
    if unit == "sec": return f"{v:.3f}"
    return f"{v:,}" if isinstance(v, int) else str(v)
def pct(v, unit): return v * 100.0 / DEN[unit] if unit in DEN else v

def judge(direction, unit, on, others):
    """On 문서 값과 다른 도구 가운데 가장 좋은 값을 견준다.
    높을수록 좋은 것(%·개수는 %로 바꿈): 차가 1%p 안이면 비슷, 1%p 넘게 높으면 앞섬, 넘게 낮으면 뒤짐.
    낮을수록 좋은 것(시간·메모리): 가장 좋은 값의 1.1배 안·1/1.1 넘으면 비슷. 횟수(막힘)는 같으면 비슷."""
    o = [x for x in others if num(x)]
    if not num(on) or not o: return None, None
    if direction == "hi":
        b = max(pct(x, unit) for x in o); d = pct(on, unit) - b
        return ("앞섬" if d > 1 else "뒤짐" if d < -1 else "비슷"), b
    b = min(o)
    if unit == "cnt":
        return ("앞섬" if on < b else "뒤짐" if on > b else "비슷"), b
    r = on / b if b else float("inf")
    return ("앞섬" if r < 1 / 1.1 else "뒤짐" if r > 1.1 else "비슷"), b

def bold_row(vals, direction, unit, name=""):
    nums = [v for v in vals if num(v)]
    note = lambda i: next((s for (h, tl), s in NOTE.items() if name.startswith(h) and TOOLS[i] == tl), "") if len(vals) == len(TOOLS) else ""
    if unit == "txt" or not nums: return [fmt(v, unit) + note(i) for i, v in enumerate(vals)]
    best = max(nums) if direction == "hi" else min(nums)
    # 다 실패한 도구 0 이 「가장 작은 값」이 되지 않게 시간·메모리는 잰 값만(0 없음)
    return [(f"**{fmt(v, unit)}**" if num(v) and abs(v - best) < 1e-9 else fmt(v, unit)) + note(i) for i, v in enumerate(vals)]

out = []
out.append("| 구역 | 잰 것 | " + " | ".join(NAMES[t] for t in TOOLS) + " |")
out.append("|---|---|" + "---|" * len(TOOLS))
for sec, name, src, d, u, cnt, vals in R:
    out.append(f"| {sec} | {name} | " + " | ".join(bold_row(vals, d, u, name)) + " |")
out.append("")
out.append("**법령(겨룬 도구가 다름)**")
out.append("")
out.append("| 잰 것 | " + " | ".join(LAWN[t] for t in LAW) + " |")
out.append("|---|" + "---|" * len(LAW))
for name, src, d, u, cnt, vals in L:
    out.append(f"| {name} | " + " | ".join(bold_row(vals, d, u)) + " |")
out.append("")

res = {"앞섬": [], "뒤짐": [], "비슷": []}
for sec, name, src, d, u, cnt, vals in R:
    if not cnt: continue
    on, others = vals[0], vals[1:]
    j, b = judge(d, u, on, others)
    if j is None: continue
    who = [NAMES[t] for t, v in zip(TOOLS[1:], others) if num(v) and abs(pct(v, u) - (b if d == "hi" else pct(b, u))) < 1e-9]
    res[j].append((name, fmt(on, u), fmt(b if d == "lo" or u not in DEN else int(round(b * DEN[u] / 100)), u), "·".join(who), src))
for name, src, d, u, cnt, vals in L:
    if not cnt: continue
    on, others = vals[0], vals[1:]
    j, b = judge(d, u, on, others)
    who = [LAWN[t] for t, v in zip(LAW[1:], others) if num(v) and abs(pct(v, u) - (b if d == "hi" else pct(b, u))) < 1e-9]
    res[j].append((name, fmt(on, u), fmt(b if d == "lo" or u not in DEN else int(round(b * DEN[u] / 100)), u), "·".join(who), src))
for k in ["앞섬", "뒤짐", "비슷"]:
    out.append(f"### {k} — {len(res[k])}개")
    out.append("")
    out.append("| 잰 것 | On | 다른 도구 가운데 가장 좋은 값 | 그 도구 | 출처 |")
    out.append("|---|---|---|---|---|")
    for r in res[k]: out.append("| " + " | ".join(r) + " |")
    out.append("")
print("\n".join(out))
json.dump({k: len(v) for k, v in res.items()}, sys.stderr, ensure_ascii=False); print(file=sys.stderr)
