# 쓰는 법: python make_t6_tasks.py <서식 묶음 폴더(manifest.jsonl 이 있는 곳)> — 파일은 재배포하지 않으므로 스스로 받아 둔 묶음이 있어야 한다.
# T6 과제 — 공공기관 신청서·양식 HWPX(재배포하지 않는 시험용 묶음) 에서 같은 서식 판은 하나만.
# 정답 칸: 표 칸 글(빈칸 뺀)이 아래 이름표와 같고, 바로 오른쪽 칸이 비어 있는 곳. 문서에 그 이름이 한 번만 있어야 함.
# 값 묶음은 모든 서식에 같다(그 서식에 있는 이름만 넣음). 이름 3개 이상인 서식을 문서 id 차례로 10개.
import json, os, re, zipfile, sys
from lxml import etree
sys.path.insert(0, os.path.dirname(__file__))
from make_gt_tables import tables_of
B = os.path.abspath(sys.argv[1])
VALUES = {"기업명": "겨루기주식회사", "회사명": "겨루기주식회사", "업체명": "겨루기주식회사", "기관명": "겨루기연구원", "상호": "겨루기상회", "법인명": "겨루기주식회사",
          "대표자": "김대표", "대표자명": "김대표", "대표자성명": "김대표", "성명": "홍길동", "사업자등록번호": "123-45-67890", "법인등록번호": "110111-1234567",
          "주소": "세종특별자치시 한누리대로 2130", "소재지": "세종특별자치시 한누리대로 2130", "전화": "044-123-4567", "전화번호": "044-123-4567", "연락처": "044-123-4567",
          "휴대전화": "010-1234-5678", "휴대폰": "010-1234-5678", "이메일": "test@example.com", "전자우편": "test@example.com", "E-mail": "test@example.com", "e-mail": "test@example.com",
          "설립일": "2020. 3. 2.", "설립일자": "2020. 3. 2.", "설립연월일": "2020. 3. 2.", "직위": "과장", "직책": "과장", "부서": "기획팀", "부서명": "기획팀", "생년월일": "1990. 1. 1.", "팩스": "044-123-4568", "FAX": "044-123-4568"}
M = [json.loads(l) for l in open(f"{B}/manifest.jsonl")]
isform = lambda d: any(w in d["name"] for w in ["서식", "신청서", "양식", "별지", "동의서", "신고서"])
# 이름이 서식인 것 먼저(id 차례), 모자라면 나머지 HWPX(공고 붙임 등)에서 id 차례로
F = sorted([d for d in M if d["fmt"] == "hwpx" and isform(d)], key=lambda d: d["id"]) + sorted([d for d in M if d["fmt"] == "hwpx" and not isform(d)], key=lambda d: d["id"])
seen = set(); tasks = []
for d in F:
    path = f"{B}/{d['file']}"
    if not os.path.exists(path): continue
    sig = re.sub(r"\(.*?\)|\[.*?\]|\d", "", d["name"])
    try: T = tables_of(path)
    except Exception: continue
    occ = {}
    for ti, t in enumerate(T):
        grid = {(c["r"], c["c"]): c for c in t["cells"]}
        for c in t["cells"]:
            lab = re.sub(r"\s", "", c["text"])
            if lab in VALUES:
                nb = grid.get((c["r"], c["c"] + c["cs"]))
                occ.setdefault(lab, []).append((ti, c["r"], c["c"], nb is not None and not nb["text"].strip(), (ti, nb["r"], nb["c"]) if nb else None, c["text"].strip()))
    # 문서 전체에서 그 이름이 한 번만: 칸 글에서 빈칸·*·:·※ 를 빼고 그 이름으로 시작하는 칸(「대표자명*」「연락처*(사무실)」 등)도 같은 이름으로 셈
    allcells = [re.sub(r"[\s*:※]", "", c["text"]) for t in T for c in t["cells"]]
    fields = []
    for lab, L in occ.items():
        n_like = sum(1 for x in allcells if x.lower().startswith(lab.lower()))
        if len(L) == 1 and L[0][3] and n_like == 1:
            fields.append({"label": L[0][5], "key": lab, "value": VALUES[lab], "target": list(L[0][4])})
    if len(fields) >= 3:
        key = tuple(sorted(f["key"] for f in fields))
        if (sig, key) in seen: continue
        seen.add((sig, key))
        tasks.append({"id": d["id"], "file": path, "name": d["name"], "fields": fields[:6]})
    if len(tasks) == 10: break
with open("lists/t6_tasks.jsonl", "w") as f:
    for t in tasks: f.write(json.dumps(t, ensure_ascii=False) + "\n")
print(len(tasks), "서식,", sum(len(t["fields"]) for t in tasks), "칸")
for t in tasks: print(t["id"], t["name"][:40], [x["label"] for x in t["fields"]])
