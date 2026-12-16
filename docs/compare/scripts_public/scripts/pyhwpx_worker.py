# python-hwpx 대표 읽기(README 「읽기」: doc.text.plain()) — 줄마다 파일 경로를 받아 JSON 한 줄로 답한다
import sys, json, traceback
from hwpx import HwpxDocument
for line in sys.stdin:
    p = line.rstrip("\n")
    try:
        doc = HwpxDocument.open(p)
        t = doc.text.plain()
        print(json.dumps({"ok": True, "text": t}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"ok": False, "err": (type(e).__name__ + ": " + str(e))[:300]}, ensure_ascii=False), flush=True)
