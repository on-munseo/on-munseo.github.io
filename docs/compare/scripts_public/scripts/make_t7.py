# T7 문서 만들기 — 형식마다 20개, 정답 글을 아는 것만.
# PDF: T1 표본 중 짝이 맞는 문서(짝 어긋남 뺌) 20개(씨앗 1215). 정답 = 짝 HWPX 압축 안 XML 의 글(hp:t, 표 칸 포함)을 직접 꺼낸 것.
# DOCX·XLSX·PPTX: 같은 20개 문서의 글(공공누리 1유형 보도자료)로 python-docx·openpyxl·python-pptx 가 만든 파일. 정답 = 넣은 글.
import json, random, re, zipfile, os, sys
from lxml import etree
sys.path.insert(0, os.path.dirname(__file__))
from make_gt_tables import tables_of
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
def body(path):
    z = zipfile.ZipFile(path); out = []
    for n in sorted([x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)], key=lambda n: int(re.findall(r"\d+", n)[-1])):
        for p in etree.fromstring(z.read(n), etree.XMLParser(huge_tree=True)).iter(HP + "p"):
            if any(a.tag == HP + "tc" for a in p.iterancestors()): continue
            t = "".join("".join(x.itertext()) for r in p.findall(HP + "run") for x in r.findall(HP + "t")).strip()
            if t: out.append(t)
    return out
def alltext(path):
    z = zipfile.ZipFile(path); out = []
    for n in sorted([x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)]):
        root = etree.fromstring(z.read(n), etree.XMLParser(huge_tree=True))
        out.append(" ".join("".join(t.itertext()) for t in root.iter(HP + "t")))
    return "\n".join(out)
docs = [json.loads(l) for l in open("lists/t1_hwpx.jsonl")]
bad = set(x["id"] for x in json.load(open("lists/t1_excluded_mismatch.json")))
docs = [d for d in docs if d["id"] not in bad]
rnd = random.Random(1215); rnd.shuffle(docs)
# 크기 25MB 넘는 원본은 PDF 짝도 큼 — 고르지 않음(형식 읽기를 보려는 것이므로 크기 한도와 섞지 않음)
docs = [d for d in docs if os.path.getsize(d["pdf"]) < 20e6 and os.path.getsize(d["file"]) < 20e6][:20]
from docx import Document; from openpyxl import Workbook; from pptx import Presentation; from pptx.util import Pt
os.makedirs("t7/files", exist_ok=True); os.makedirs("t7/gt", exist_ok=True)
L = []
for k, d in enumerate(docs, 1):
    i = f"{k:02d}"
    # PDF
    os.symlink(d["pdf"], f"t7/files/pdf_{i}.pdf") if not os.path.exists(f"t7/files/pdf_{i}.pdf") else None
    open(f"t7/gt/pdf_{i}.txt", "w").write(alltext(d["file"]))
    P = body(d["file"])[:25]; T = [t for t in tables_of(d["file"]) if t["rows"] >= 2 and t["cols"] >= 2 and t["depth"] == 0][:2]
    grid = lambda t: [[next((c["text"] for c in t["cells"] if c["r"] == r and c["c"] == cc), "") for cc in range(t["cols"])] for r in range(t["rows"])]
    # DOCX: 문단 + 표
    doc = Document(); g = []
    for p in P: doc.add_paragraph(p); g.append(p)
    for t in T:
        G = grid(t); tb = doc.add_table(rows=len(G), cols=len(G[0]))
        for r, row in enumerate(G):
            for c, v in enumerate(row): tb.cell(r, c).text = v; g.append(v)
    doc.save(f"t7/files/docx_{i}.docx"); open(f"t7/gt/docx_{i}.txt", "w").write("\n".join(g))
    # XLSX: 첫 시트에 문단(한 줄에 하나), 둘째 시트부터 표
    wb = Workbook(); ws = wb.active; ws.title = "본문"; g = []
    for r, p in enumerate(P[:15], 1): ws.cell(r, 1, p); g.append(p)
    for n, t in enumerate(T, 1):
        w2 = wb.create_sheet(f"표{n}")
        for r, row in enumerate(grid(t), 1):
            for c, v in enumerate(row, 1): w2.cell(r, c, v); g.append(v)
    wb.save(f"t7/files/xlsx_{i}.xlsx"); open(f"t7/gt/xlsx_{i}.txt", "w").write("\n".join(g))
    # PPTX: 쪽마다 제목 1 + 글 3줄
    pr = Presentation(); g = []
    for s in range(0, min(len(P), 16), 4):
        sl = pr.slides.add_slide(pr.slide_layouts[1]); sl.shapes.title.text = P[s][:60]; g.append(P[s][:60])
        body_tf = sl.placeholders[1].text_frame; first = True
        for p in P[s + 1:s + 4]:
            if first: body_tf.text = p; first = False
            else: body_tf.add_paragraph().text = p
            g.append(p)
    pr.save(f"t7/files/pptx_{i}.pptx"); open(f"t7/gt/pptx_{i}.txt", "w").write("\n".join(g))
    L.append({"n": i, "src": d["id"]})
with open("lists/t7_sources.jsonl", "w") as f:
    for x in L: f.write(json.dumps(x) + "\n")
with open("lists/t7_files.jsonl", "w") as f:
    for x in L:
        for fmt, ext in (("pdf", "pdf"), ("docx", "docx"), ("xlsx", "xlsx"), ("pptx", "pptx")):
            f.write(json.dumps({"id": f"{fmt}_{x['n']}", "file": os.path.abspath(f"t7/files/{fmt}_{x['n']}.{ext}")}) + "\n")
print("만듦", len(L) * 4)
