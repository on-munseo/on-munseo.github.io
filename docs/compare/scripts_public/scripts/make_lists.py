# 문서 목록 만들기 — T1(HWPX 300개, 씨앗 1215), T2(HWP 중 PDF 짝 있는 것 전부)
# 쓰는 법: python make_lists.py <코퍼스 폴더(manifest.jsonl 이 있는 곳)> — 표본을 어떻게 뽑았는지 보이는 대본.
# 이번 측정과 같은 문서로 재려면 이것 대신 make_local_lists.py 를 쓴다(공개 목록 → 내 컴퓨터 경로).
import json, random, os, sys
B = os.path.abspath(sys.argv[1])
M = [json.loads(l) for l in open(f"{B}/manifest.jsonl")]
byid = {m["id"]: m for m in M}
def has_pdf(m):
    p = byid.get(m.get("pair") or "")
    return p and p["fmt"] == "pdf" and os.path.exists(f"{B}/{p['file']}") and os.path.exists(f"{B}/{m['file']}")
hwpx = sorted([m for m in M if m["fmt"] == "hwpx" and has_pdf(m)], key=lambda m: m["id"])
hwp = sorted([m for m in M if m["fmt"] == "hwp" and has_pdf(m)], key=lambda m: m["id"])
rnd = random.Random(1215)
t1 = rnd.sample(hwpx, 300)
os.makedirs("lists", exist_ok=True)
for name, L in (("t1_hwpx.jsonl", t1), ("t2_hwp.jsonl", hwp)):
    with open(f"lists/{name}", "w") as f:
        for m in L:
            p = byid[m["pair"]]
            f.write(json.dumps({"id": m["id"], "file": f"{B}/{m['file']}", "pdf": f"{B}/{p['file']}", "sha256": m["sha256"], "pdf_sha256": p["sha256"]}, ensure_ascii=False) + "\n")
print("hwpx with pdf", len(hwpx), "-> t1", len(t1), "| hwp total", sum(m['fmt']=='hwp' for m in M), "with pdf", len(hwp))
