# T5 고치기(라이브러리·스킬 대본) — python run_t5_cli.py <도구>
import json, os, subprocess, sys, time, shutil, tempfile
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tool = sys.argv[1]; W = f"work/t5/{tool}"; O = f"t5/out/{tool}"; os.makedirs(W, exist_ok=True); os.makedirs(O, exist_ok=True)
NODE = (shutil.which("node") or "node")
PYH = '''import sys
from hwpx import HwpxDocument
d = HwpxDocument.open(sys.argv[1]); n = d.text.replace(sys.argv[3], sys.argv[4]%s); d.save(sys.argv[2]); print("바꾼 수", n)'''
def cmd(t, inp, out):
    if tool == "pyhwpx": return ["tools/venv_python_hwpx/bin/python", "-c", PYH % "", inp, out, t["find"], t["to"]], None
    if tool == "pyhwpx_all": return ["tools/venv_python_hwpx/bin/python", "-c", PYH % ", everywhere=True", inp, out, t["find"], t["to"]], None
    if tool == "imsebeom": return ["tools/venv_bench/bin/python", "tools/src/imsebeom_hwpx-skills/hwpx/scripts/hwpx_edit.py", inp, "-o", out, "--replace", f"{t['find']}={t['to']}"], None
    if tool == "claw": return [NODE, "tools/src/DoHyun468_claw-hwp/plugins/claw-hwp/skills/hwp/scripts/hwpx-edit.js"], json.dumps({"path": inp, "output": out, "operations": [{"type": "replace_text", "find": t["find"], "replace": t["to"]}]}, ensure_ascii=False)
    if tool == "jkf87skill":
        mp = f"{W}/{t['id']}_map.json"; json.dump({t["find"]: t["to"]}, open(mp, "w"), ensure_ascii=False)
        return ["tools/venv_jkf87skill/bin/python", "tools/src/jkf87_hwpx-skill/scripts/fill_hwpx.py", "replace", inp, out, "--map", mp], None
tasks = [json.loads(l) for l in open("lists/t5_tasks.jsonl")]
def run(t, inp, out):
    c, stdin = cmd(t, inp, out)
    return subprocess.run(c, input=stdin, capture_output=True, text=True, timeout=60)
shutil.copy(tasks[0]["file"], f"{W}/_warm.hwpx")
try: run(tasks[0], f"{W}/_warm.hwpx", f"{O}/_warm.hwpx")
except Exception: pass
for f in os.listdir(W) + os.listdir(O):
    if f.startswith("_warm"):
        for d in (W, O):
            if os.path.exists(f"{d}/{f}"): os.remove(f"{d}/{f}")
with open(f"raw/t5_{tool}.jsonl", "w") as R:
    for t in tasks:
        inp, out = f"{W}/{t['id']}.hwpx", f"{O}/{t['id']}.hwpx"; shutil.copy(t["file"], inp)
        if os.path.exists(out): os.remove(out)
        t0 = time.perf_counter()
        try:
            p = run(t, inp, out); rec = {"id": t["id"], "ok": p.returncode == 0 and os.path.exists(out), "rc": p.returncode, "msg": (p.stdout[-200:] + " | " + p.stderr[-300:])}
        except subprocess.TimeoutExpired: rec = {"id": t["id"], "ok": False, "timeout": True}
        rec["ms"] = round((time.perf_counter() - t0) * 1000); rec["load"] = "%.2f" % os.getloadavg()[0]
        R.write(json.dumps(rec, ensure_ascii=False) + "\n")
print("t5", tool, "끝")
