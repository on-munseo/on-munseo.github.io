# python-hwpx 로 만들기(어댑터): 덩이마다 add_paragraph, 표는 add_table + set_cell_text. 사용: python pyhwpx_make.py blocks.json out.hwpx [--style]
import json, sys
from hwpx import HwpxDocument
B = json.load(open(sys.argv[1])); doc = HwpxDocument.new()
STYLE = len(sys.argv) > 3 and sys.argv[3] == "--style"  # 제목을 굵게·크게(# 16pt, ## 13pt) — doc.styles.ensure_run
for b in B:
    if b["type"] == "table":
        rows = [b["headers"]] + b["rows"]
        t = doc.add_table(len(rows), len(b["headers"]))
        for r, row in enumerate(rows):
            for c, v in enumerate(row): t.set_cell_text(r, c, v)
    elif b["type"] == "heading" and STYLE:
        doc.add_paragraph(b["text"], char_pr_id_ref=doc.styles.ensure_run(bold=True, size=16 if b["level"] == 1 else 13))
    elif STYLE:  # 새 문단은 앞 문단 모양을 이어받으므로(기본값) 본문은 보통 글자로 정해 줌
        doc.add_paragraph(b["text"], char_pr_id_ref=doc.styles.ensure_run(bold=False, size=10))
    else:
        doc.add_paragraph(b["text"])
doc.save(sys.argv[2])
