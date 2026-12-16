# 읽기 측정(라이브러리·명령줄·스킬 대본) — python run_read_cli.py <과제> <도구> <목록.jsonl> [--speed]
# 명령줄·스킬 대본은 문서마다 새로 부른다(그 도구를 쓰는 보통 방법). python-hwpx 는 한 번 띄운 일꾼에게 경로를 넘긴다.
import shutil, json, os, subprocess, sys, time, select
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
task, tool, lst = sys.argv[1:4]; speed = "--speed" in sys.argv
T = 60
C = "tools/src/DoHyun468_claw-hwp/plugins/claw-hwp/skills/hwp/scripts/extract_text.js"
NODE = (shutil.which("node") or "node")
CMDS = {
  "claw": lambda f: [NODE, C, f],
  "claw_md": lambda f: [NODE, C, "--format", "markdown", f],
  "jkf87skill": lambda f: ["tools/venv_jkf87skill/bin/python", "tools/src/jkf87_hwpx-skill/scripts/text_extract.py", f],
  "jkf87skill_tables": lambda f: ["tools/venv_jkf87skill/bin/python", "tools/src/jkf87_hwpx-skill/scripts/text_extract.py", f, "--include-tables"],
  "imsebeom": lambda f: ["tools/venv_bench/bin/python", "tools/src/imsebeom_hwpx-skills/hwpx/scripts/hwpx_edit.py", f, "--list-text"],
}
docs = [json.loads(l) for l in open(lst)]
odir = f"out/{task}/{tool}"; os.makedirs(odir, exist_ok=True)
rawf = f"raw/{task}_{tool}{'_speed' if speed else ''}.jsonl"
done = set(json.loads(l)["id"] for l in open(rawf)) if os.path.exists(rawf) else set()
worker = None
def start_worker():
    return subprocess.Popen(["tools/venv_python_hwpx/bin/python", "scripts/pyhwpx_worker.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
def run(f):
    global worker
    if tool == "pyhwpx":
        if worker is None: worker = start_worker()
        worker.stdin.write(f + "\n"); worker.stdin.flush()
        r, _, _ = select.select([worker.stdout], [], [], T)
        if not r:
            worker.kill(); worker = None; return {"ok": False, "timeout": True, "err": "TIMEOUT"}, ""
        d = json.loads(worker.stdout.readline())
        return ({"ok": True}, d["text"]) if d["ok"] else ({"ok": False, "err": d["err"]}, "")
    try:
        p = subprocess.run(CMDS[tool](f), capture_output=True, text=True, timeout=T)
    except subprocess.TimeoutExpired:
        return {"ok": False, "timeout": True, "err": "TIMEOUT"}, ""
    if p.returncode != 0:
        return {"ok": False, "err": ("rc=%d " % p.returncode + p.stderr[-300:])}, p.stdout
    return {"ok": True}, p.stdout
# 데우기 1번
run(docs[0]["file"])
with open(rawf, "a") as out:
    for d in docs:
        if d["id"] in done: continue
        t0 = time.perf_counter(); rec, text = run(d["file"]); ms = (time.perf_counter() - t0) * 1000
        open(f"{odir}/{d['id']}.txt", "w").write(text)
        rec.update(id=d["id"], ms=round(ms), len=len(text), load="%.2f" % os.getloadavg()[0])
        out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
print(task, tool, "끝", len(docs))
