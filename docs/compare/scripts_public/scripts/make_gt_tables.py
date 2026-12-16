# T3 정답 — HWPX 압축 안 Contents/section*.xml 의 표(hp:tbl)를 직접 읽는다.
# 표마다: 행 수(rowCnt)·열 수(colCnt)·칸(rowAddr·colAddr·rowSpan·colSpan·글)·겹 깊이(표 안 표면 1 이상)
# 칸 글 = 그 칸에 바로 속한 문단의 hp:t 글(안쪽 표의 글은 안쪽 표에 셈)
import json, re, sys, zipfile
from lxml import etree
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
def cell_text(tc):
    out = []
    for t in tc.iter(HP + "t"):
        # 가장 가까운 조상 tc 가 이 칸일 때만
        p = t.getparent()
        while p is not None and p.tag != HP + "tc": p = p.getparent()
        if p is tc: out.append("".join(t.itertext()))
    return "".join(out)
def tables_of(path):
    z = zipfile.ZipFile(path)
    secs = sorted([n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[-1]))
    res = []
    for s in secs:
        root = etree.fromstring(z.read(s), etree.XMLParser(huge_tree=True, recover=True))
        for tbl in root.iter(HP + "tbl"):
            depth = 0; p = tbl.getparent()
            while p is not None:
                if p.tag == HP + "tbl": depth += 1
                p = p.getparent()
            cells = []
            for tr in tbl.findall(HP + "tr"):
                for tc in tr.findall(HP + "tc"):
                    a = tc.find(HP + "cellAddr"); sp = tc.find(HP + "cellSpan")
                    cells.append({"r": int(a.get("rowAddr", 0)) if a is not None else None, "c": int(a.get("colAddr", 0)) if a is not None else None,
                                  "rs": int(sp.get("rowSpan", 1)) if sp is not None else 1, "cs": int(sp.get("colSpan", 1)) if sp is not None else 1,
                                  "text": cell_text(tc)})
            res.append({"rows": int(tbl.get("rowCnt", 0)), "cols": int(tbl.get("colCnt", 0)), "depth": depth, "n_cells": len(cells), "cells": cells})
    return res
if __name__ == "__main__":
    docs = [json.loads(l) for l in open(sys.argv[1])]
    with open("gt/tables_t1.jsonl", "w") as f:
        for d in docs:
            try: T = tables_of(d["file"]); err = None
            except Exception as e: T = []; err = repr(e)[:200]
            f.write(json.dumps({"id": d["id"], "tables": T, "err": err}, ensure_ascii=False) + "\n")
    rows = [json.loads(l) for l in open("gt/tables_t1.jsonl")]
    withT = [r for r in rows if r["tables"]]
    print("문서", len(rows), "표 있는 문서", len(withT), "표 합계", sum(len(r["tables"]) for r in rows),
          "겉 표", sum(1 for r in rows for t in r["tables"] if t["depth"] == 0), "1칸 상자", sum(1 for r in rows for t in r["tables"] if t["rows"] == 1 and t["cols"] == 1), "오류", sum(1 for r in rows if r["err"]))
