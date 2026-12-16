# T6 서식 채우기(스킬 대본) — python run_t6_cli.py <도구>
# jkf87skill: fill_hwpx.py fill <원본> <결과> --values {이름:값}.json
# claw: secure-fill.mjs fill --auto --profile <이름: 값 줄 글> --form <원본> --out <결과> (SKILL.md 의 빈 서식 한 줄 방법)
import json, os, subprocess, sys, time, shutil
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tool = sys.argv[1]; W = f"work/t6/{tool}"; O = f"t6/out/{tool}"; os.makedirs(W, exist_ok=True); os.makedirs(O, exist_ok=True)
NODE = (shutil.which("node") or "node")
def cmd(t, inp, out):
    vals = {f["label"]: f["value"] for f in t["fields"]}
    if tool == "jkf87skill":
        vp = f"{W}/{t['id']}_values.json"; json.dump(vals, open(vp, "w"), ensure_ascii=False)
        return ["tools/venv_jkf87skill/bin/python", "tools/src/jkf87_hwpx-skill/scripts/fill_hwpx.py", "fill", inp, out, "--values", vp]
    if tool == "claw":
        pp = f"{W}/{t['id']}_profile.txt"; open(pp, "w").write("".join(f"{k}: {v}\n" for k, v in vals.items()))
        return [NODE, "tools/src/DoHyun468_claw-hwp/plugins/claw-hwp/skills/hwp/scripts/secure-fill.mjs", "fill", "--auto", "--profile", pp, "--form", inp, "--out", out]
tasks = [json.loads(l) for l in open("lists/t6_tasks.jsonl")]
env = {**os.environ, "HOME": os.path.abspath(W)}  # claw 가 영구 프로필(~/.claw-hwp)을 사용자 집에 쓰지 않게
shutil.copy(tasks[0]["file"], f"{W}/_warm.hwpx")
try: subprocess.run(cmd(tasks[0], f"{W}/_warm.hwpx", f"{O}/_warm.hwpx"), capture_output=True, timeout=60, env=env)
except Exception: pass
for d in (W, O):
    for f in os.listdir(d):
        if f.startswith("_warm"): os.remove(f"{d}/{f}")
with open(f"raw/t6_{tool}.jsonl", "w") as R:
    for t in tasks:
        inp, out = f"{W}/{t['id']}.hwpx", f"{O}/{t['id']}.hwpx"; shutil.copy(t["file"], inp)
        if os.path.exists(out): os.remove(out)
        t0 = time.perf_counter()
        try:
            p = subprocess.run(cmd(t, inp, out), capture_output=True, text=True, timeout=60, env=env)
            rec = {"id": t["id"], "ok": os.path.exists(out), "rc": p.returncode, "msg": (p.stdout[-300:] + " | " + p.stderr[-300:])}
        except subprocess.TimeoutExpired: rec = {"id": t["id"], "ok": False, "timeout": True}
        rec["ms"] = round((time.perf_counter() - t0) * 1000); rec["load"] = "%.2f" % os.getloadavg()[0]
        R.write(json.dumps(rec, ensure_ascii=False) + "\n")
print("t6", tool, "끝")
