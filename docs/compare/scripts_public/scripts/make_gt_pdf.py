# 정답 글 만들기 — PDF 에서 pdfminer.six 로 글을 꺼낸다(중립 도구). 사용: python make_gt_pdf.py lists/t1_hwpx.jsonl ...
import json, sys, os
from concurrent.futures import ProcessPoolExecutor
from pdfminer.high_level import extract_text
def one(d):
    out = f"gt/pdf_{d['id']}.txt"
    if os.path.exists(out): return d["id"], "skip"
    try:
        t = extract_text(d["pdf"])
        open(out, "w").write(t); return d["id"], len(t)
    except Exception as e:
        return d["id"], "ERR " + repr(e)[:200]
if __name__ == "__main__":
  docs = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
  with ProcessPoolExecutor(4) as ex:
    for i, r in ex.map(one, docs):
        if isinstance(r, str) and r.startswith("ERR"): print(i, r)
  print("done", len(docs))
