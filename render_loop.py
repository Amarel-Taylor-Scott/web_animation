#!/usr/bin/env python3
"""render_loop.py — the autonomous content factory ("Ralph for renders").

Runs forever (or for --hours N), pulling jobs from a deterministic, infinite
catalog of (scene × params × seed) variants. For each job it:
  1. memory-gates  (defer while free RAM is low — one Chrome at a time host)
  2. renders the master offline   (render_scene_offline.py, deterministic)
  3. gates it       (verify_postable.sh — rejects stutter/silent clips)
  4. composes a captioned + branded postable into output/auto/<scene>/
  5. logs + checkpoints state so it resumes exactly where it left off.

No LLM is in this loop, so it costs nothing to run for days and never drifts.
It draws from the existing scene engines, whose param spaces are effectively
unlimited (seeds, moods, cams, the Day-N series), so it does not run dry.

  PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
  $PY render_loop.py --list                 # show the catalog
  $PY render_loop.py --once                 # produce exactly one video
  $PY render_loop.py --hours 12             # run for 12 hours then stop
  nohup $PY render_loop.py >/dev/null 2>&1 & # run for days, detached
  $PY render_loop.py --status               # how many produced / where

Stop a detached loop with:  touch output/auto/STOP   (graceful, after current job)
"""
import argparse, itertools, json, os, subprocess, sys, time
from pathlib import Path

import voxel_world_series as vws

REPO = Path(__file__).resolve().parent
PY   = str(REPO.parent / "image_gen_v1" / ".venv" / "bin" / "python")
OUT  = REPO / "output"
AUTO = OUT / "auto"
STATE= AUTO / "loop_state.json"
LOG  = AUTO / "loop.log"
MAN  = AUTO / "manifest.jsonl"
STOP = AUTO / "STOP"
BRAND= "LUXEPROMPTING"
SIZE = "720x1280"
MEM_MIN_GB = 4              # defer a job while available RAM is below this

# ---------------------------------------------------------------- catalog
# Each scene: name, file, seconds, base_seed, ordered axes (key,[values]),
# a hook(params)->caption, a cta, and a folder. A variant index v maps to a
# combo of the axes (cartesian product), and the seed bumps once all combos
# for the current seed are exhausted — so it cycles every look, then explores
# new seeds, forever.
def cap(s): return str(s).title()
CATALOG = [
  dict(name="world", kind="voxel_world", folder="world"),
  dict(name="city", file="voxel-city.html", seconds=44, base_seed=5,
       axes=[("mood",["night"]),("cam",["orbit"]),("day",list(range(1,25)))],
       hook=lambda p:f"Day {p['day']} of building a city with AI",
       cta="Follow the build, day by day", folder="city"),
  dict(name="kingdom", file="voxel-kingdom.html", seconds=44, base_seed=4,
       axes=[("mood",["night"]),("cam",["orbit"]),("day",list(range(1,25)))],
       hook=lambda p:f"Day {p['day']} of building an open-world RPG with AI",
       cta="Follow the build", folder="kingdom"),
  dict(name="royale", file="battle-royale.html", seconds=50, base_seed=5,
       axes=[("mood",["night","dusk","day"]),("day",[1,3,5,8,12,16,20])],
       hook=lambda p:f"Day {p['day']} of coding a battle royale with AI",
       cta="Follow for Day "+"N", folder="royale"),
  dict(name="colorwar", file="color-war.html", seconds=44, base_seed=2,
       axes=[("balls",[38])],
       hook=lambda p:"Which color wins? \U0001F534\U0001F535\U0001F7E2\U0001F7E1 comment your team",
       cta="Comment before it ends", folder="colorwar"),
  dict(name="fireworks", file="fireworks-finale.html", seconds=36, base_seed=3,
       axes=[("mood",["classic","gold","rainbow","aqua"])],
       hook=lambda p:"Every burst plays a note — the sky performs a melody",
       cta="Sound on \U0001F50A", folder="fireworks"),
  dict(name="piano", file="piano-visualizer.html", seconds=40, base_seed=2,
       axes=[("bpm",[92,84,100])],
       hook=lambda p:"AI composed this melody AND built the visualizer — one prompt",
       cta="Sound on \U0001F50A — follow", folder="piano"),
  dict(name="isle", file="floating-isle.html", seconds=60, base_seed=3,
       axes=[("mood",["day","night","golden"]),("cam",["orbit"])],
       hook=lambda p:"A whole island, built one block at a time",
       cta="Follow for daily builds", folder="isle"),
  dict(name="tower", file="tower-collapse.html", seconds=38, base_seed=2,
       axes=[("mood",["day","dusk","night"]),("cam",["orbit","low"])],
       hook=lambda p:"126 bricks, one wrecking ball, real physics",
       cta="Follow for more physics", folder="tower"),
  dict(name="marble", file="marble-symphony.html", seconds=52, base_seed=4,
       axes=[("song",["ode","elise","canon"]),("cam",["auto"])],
       hook=lambda p:f"These marbles are playing {'Ode to Joy' if p['song']=='ode' else 'Fur Elise' if p['song']=='elise' else 'Canon in D'}",
       cta="Sound on \U0001F50A", folder="marble"),
]

def log(msg):
    line=time.strftime("%Y-%m-%d %H:%M:%S")+"  "+msg
    print(line, flush=True)
    AUTO.mkdir(parents=True, exist_ok=True)
    with open(LOG,"a") as f: f.write(line+"\n")

def free_gb():
    try:
        out=subprocess.run(["free","-g"],capture_output=True,text=True).stdout
        for ln in out.splitlines():
            if ln.lower().startswith("mem:"): return int(ln.split()[6])
    except Exception: pass
    return 99

def build_job(sc, v):
    if sc.get("kind") == "voxel_world":
        spec = vws.world_day(v + 1)
        folder = AUTO / sc["folder"]
        name = f"loop-world-day{spec.day:02d}-s{spec.params['seed']}"
        return dict(scene=spec.scene, seconds=spec.seconds, params=spec.query, name=name,
                    master=OUT/f"{name}.mp4", post=folder/f"{name}.mp4",
                    hook=spec.hook, cta=spec.cta, folder=folder)

    keys=[k for k,_ in sc["axes"]]; vals=[vv for _,vv in sc["axes"]]
    prod=list(itertools.product(*vals)); combo=prod[v % len(prod)]
    seed=sc["base_seed"] + (v // len(prod))
    params={k:c for k,c in zip(keys,combo)}; params["seed"]=seed; params["autostart"]=1
    pstr="&".join(f"{k}={params[k]}" for k in params)
    tag="-".join(str(params[k]) for k in keys)
    name=f"loop-{sc['name']}-{tag}-s{seed}"
    folder=AUTO/sc["folder"]
    return dict(scene=sc["file"], seconds=sc["seconds"], params=pstr, name=name,
                master=OUT/f"{name}.mp4", post=folder/f"{name}.mp4",
                hook=sc["hook"](params), cta=sc["cta"], folder=folder)

def render(job):
    job["folder"].mkdir(parents=True, exist_ok=True)
    if job["master"].exists():
        return True
    scene_path=job["scene"] if job["scene"].startswith("scenes/") else "scenes/"+job["scene"]
    r=subprocess.run([PY,"render_scene_offline.py",scene_path,"--seconds",str(job["seconds"]),
                      "--fps","30","--size",SIZE,"--params",job["params"],"--name",job["name"]],
                     cwd=REPO, capture_output=True, text=True, timeout=2400)
    if not job["master"].exists():
        (AUTO/"last_error.txt").write_text((r.stdout or "")[-1500:]+"\n---STDERR---\n"+(r.stderr or "")[-1500:])
    return job["master"].exists()

def gate(master):
    r=subprocess.run(["./verify_postable.sh",str(master)],cwd=REPO,capture_output=True,text=True)
    return r.returncode==0

def compose(job):
    r=subprocess.run([PY,"compose_clip.py",str(job["master"]),"--hook",job["hook"],
                      "--cta",job["cta"],"--brand",BRAND,"--end-card","3","--out",str(job["post"])],
                     cwd=REPO, capture_output=True, text=True, timeout=600)
    return job["post"].exists()

def load_state():
    if STATE.exists():
        try: return json.loads(STATE.read_text())
        except Exception: pass
    return {"i":0,"counts":{},"produced":0,"failed":0}
def save_state(st):
    AUTO.mkdir(parents=True,exist_ok=True); STATE.write_text(json.dumps(st,indent=1))

def main():
    ap=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours",type=float,default=720.0)   # default ~30 days
    ap.add_argument("--once",action="store_true")
    ap.add_argument("--list",action="store_true")
    ap.add_argument("--status",action="store_true")
    a=ap.parse_args()

    if a.list:
        for sc in CATALOG:
            if sc.get("kind") == "voxel_world":
                print(f"  {sc['name']:10s} {'voxel-world series':24s} 40 days × ∞ seed epochs  → output/auto/{sc['folder']}/")
                continue
            combos=1
            for _,vv in sc["axes"]: combos*=len(vv)
            print(f"  {sc['name']:10s} {sc['file']:24s} {combos} looks × ∞ seeds  → output/auto/{sc['folder']}/")
        return
    if a.status:
        st=load_state(); n=len(list(AUTO.rglob('loop-*.mp4'))) if AUTO.exists() else 0
        print(f"produced(postables on disk): {n}   produced(counter): {st['produced']}   failed: {st['failed']}   next index: {st['i']}")
        print(f"folders: output/auto/<scene>/   log: output/auto/loop.log   stop: touch {STOP}")
        return

    AUTO.mkdir(parents=True,exist_ok=True)
    if STOP.exists(): STOP.unlink()
    st=load_state(); t_end=time.time()+a.hours*3600
    log(f"== render loop start ==  hours={a.hours}  produced_so_far={st['produced']}")
    while time.time()<t_end:
        if STOP.exists(): log("STOP file seen — exiting gracefully."); break
        sc=CATALOG[st["i"] % len(CATALOG)]; st["i"]+=1
        v=st["counts"].get(sc["name"],0); st["counts"][sc["name"]]=v+1
        job=build_job(sc,v)
        if job["post"].exists():
            continue
        fg=free_gb()
        if fg<MEM_MIN_GB:
            log(f"mem {fg}G < {MEM_MIN_GB}G — deferring 90s"); time.sleep(90); st["i"]-=1; st["counts"][sc["name"]]=v; continue
        log(f"[{sc['name']}] {job['name']}  ({job['params']})")
        try:
            if not render(job):  log(f"  render FAILED — skip"); st["failed"]+=1; save_state(st); continue
            if not gate(job["master"]): log(f"  GATE FAILED (stutter/silent) — skip"); st["failed"]+=1; save_state(st); continue
            if not compose(job): log(f"  compose FAILED — skip"); st["failed"]+=1; save_state(st); continue
        except Exception as e:
            log(f"  ERROR {e}"); st["failed"]+=1; save_state(st); continue
        st["produced"]+=1; save_state(st)
        with open(MAN,"a") as f: f.write(json.dumps({"t":time.strftime("%Y-%m-%dT%H:%M:%S"),"scene":sc["name"],
            "post":str(job["post"].relative_to(REPO)),"hook":job["hook"]})+"\n")
        log(f"  ✓ {job['post'].relative_to(REPO)}   (total {st['produced']})")
        if a.once: break
    log(f"== render loop stop ==  produced={st['produced']} failed={st['failed']}")

if __name__=="__main__":
    main()
