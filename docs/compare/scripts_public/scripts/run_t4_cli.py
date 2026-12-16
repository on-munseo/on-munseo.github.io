# T4 만들기(라이브러리·스킬 대본) — python run_t4_cli.py <도구>
import json, os, subprocess, sys, time, glob
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tool = sys.argv[1]; W = f"t4/out/{tool}"; os.makedirs(W, exist_ok=True)
CMD = {
  "pyhwpx": lambda i, o: ["tools/venv_python_hwpx/bin/python", "scripts/pyhwpx_make.py", f"t4/blocks/{i}.json", o],
  "pyhwpx_style": lambda i, o: ["tools/venv_python_hwpx/bin/python", "scripts/pyhwpx_make.py", f"t4/blocks/{i}.json", o, "--style"],
  "claw": lambda i, o: ["tools/venv_bench/bin/python", "scripts/claw_make.py", f"t4/blocks/{i}.json", o],
  "jkf87skill": lambda i, o: ["tools/venv_jkf87skill/bin/python", "tools/src/jkf87_hwpx-skill/scripts/md2hwpx.py", f"t4/manuscripts/{i}.md", "-o", o],
  "imsebeom": lambda i, o: ["tools/venv_bench/bin/python", "tools/src/imsebeom_hwpx-skills/hwpx/scripts/hwpx_build.py", f"t4/manuscripts/{i}.md", "-o", o],
}[tool]
ids = sorted(os.path.basename(p)[:-3] for p in glob.glob("t4/manuscripts/*.md"))
subprocess.run(CMD(ids[0], f"{W}/_warm.hwpx"), capture_output=True, timeout=60)
for f in glob.glob(f"{W}/_warm*"): os.remove(f)
with open(f"raw/t4_make_{tool}.jsonl", "w") as R:
    for i in ids:
        o = f"{W}/{i}.hwpx"
        if os.path.exists(o): os.remove(o)
        t0 = time.perf_counter()
        try:
            p = subprocess.run(CMD(i, o), capture_output=True, text=True, timeout=60)
            rec = {"id": i, "ok": p.returncode == 0 and os.path.exists(o), "rc": p.returncode, "msg": (p.stdout[-200:] + " | " + p.stderr[-300:])}
        except subprocess.TimeoutExpired:
            rec = {"id": i, "ok": False, "timeout": True}
        rec["ms"] = round((time.perf_counter() - t0) * 1000); rec["load"] = "%.2f" % os.getloadavg()[0]
        R.write(json.dumps(rec, ensure_ascii=False) + "\n")
print("t4", tool, "끝")
