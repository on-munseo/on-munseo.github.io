#!/usr/bin/env python3
"""python-hwpx 일꾼: 표준 입력으로 경로 한 줄 → HwpxDocument.open(경로).text.plain() (기본 설정 — 7.0 에서 export_text 가 없어지고 이것으로 바뀜) 결과 JSON 한 줄."""
import sys, json
from hwpx import HwpxDocument
sys.stdout.write('READY\n'); sys.stdout.flush()
for line in sys.stdin:
    p = line.rstrip('\n')
    try:
        doc = HwpxDocument.open(p)
        txt = doc.text.plain()
        try:
            doc.close()
        except Exception:
            pass
        out = {'ok': True, 'text': txt}
    except BaseException as e:
        out = {'ok': False, 'err': (type(e).__name__ + ': ' + str(e))[:600]}
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + '\n'); sys.stdout.flush()
