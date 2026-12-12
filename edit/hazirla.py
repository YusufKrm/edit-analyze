import json, os, sys, subprocess, glob, time

plan = json.load(open(sys.argv[1], encoding="utf-8"))
FF = os.environ.get("FFMPEG_EXE") or (glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\**\bin\ffmpeg.exe"), recursive=True) or ["ffmpeg"])[0]
S = plan["size"]
os.makedirs("edit/cache", exist_ok=True)
PAD = 0.05
jobs = []
for sid, sh in plan["shots"].items():
    out = f"edit/cache/{sid}.mp4"
    if os.path.exists(out):
        continue
    a, b = sh["win"]
    a0 = max(0, a - PAD)
    vf = (f"crop=1080:1080:{sh['x0']}:0,scale={S}:{S}:flags=lanczos,"
          "minterpolate=fps=120:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    cmd = [FF, "-v", "error", "-ss", f"{a0:.3f}", "-i", plan["source"], "-t", f"{b - a0 + PAD:.3f}",
           "-vf", vf, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p", "-y", out]
    jobs.append((sid, cmd, a0))
running = []
t0 = time.time()
while jobs or running:
    while jobs and len(running) < 4:
        sid, cmd, a0 = jobs.pop(0)
        running.append((sid, subprocess.Popen(cmd)))
    for r in running[:]:
        if r[1].poll() is not None:
            print(f"{r[0]} done rc={r[1].returncode} t={time.time() - t0:.0f}s", flush=True)
            running.remove(r)
    time.sleep(0.5)
meta = {sid: {"cache_start": max(0, sh["win"][0] - PAD)} for sid, sh in plan["shots"].items()}
json.dump(meta, open("edit/cache/meta.json", "w"), indent=1)
print("all done")
