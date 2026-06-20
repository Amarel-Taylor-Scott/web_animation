#!/usr/bin/env python3
"""voxel_saga — a CONTINUOUS, day-by-day voxel world series.

One persistent world (fixed seed) built additively across days via
`scenes/voxel-city.html?seed=S&day=N`: the scene draws every plot with
buildDay<=N, so earlier days stand from frame 1 and *today's* construction
animates in. Day N's video therefore literally continues from where day N-1
ended — "start a city, settle, build a house, a church…, and keep going the next
day from where the last video left off."

A ledger (`output/voxel-saga/saga.json`) remembers the last rendered day, so
`voxel_saga.py next` always renders the *next* episode.

    PY=/home/username/code_projects/codemap/.venv/bin/python
    $PY voxel_saga.py status                 # where the saga is
    $PY voxel_saga.py next                    # render the next day, continuing the world
    $PY voxel_saga.py run --days 5            # render the next 5 days
    $PY voxel_saga.py render --day 7          # render a specific day
    $PY voxel_saga.py plan --days 1-12        # show the narrative beats
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
# voxel-village = gradual build (trees->house->church->market->spread) with a
# built-in cinematic camera tour (wide overview -> pan -> push-in -> pull back).
SCENE = "scenes/voxel-village-hq.html"   # realistic: GPU sky+shadows, smaller voxels, animated build
OUT = HERE / "output"
POST = OUT / "voxel-saga"
LEDGER = POST / "village_saga.json"

SEED = 1337           # fixed -> one consistent world across every episode
SIZE = "2160x3840"   # 4K portrait (north star), rendered on the GPU
SECONDS = 60         # long-form episodes
FPS = 24
BRAND = "LUXEPROMPTING"
MAX_DAY = 40          # voxel-city clamps day to 1..40 (the world is "complete" at 40)
PY = sys.executable

# Narrative arc: each day's beat (hook caption). The voxel-city build order is a
# deterministic city growth; these captions tell the story over the top, matching
# the "clear land -> settle -> house -> church -> town -> skyline" progression.
BEATS = [
    "Day 1 — clearing the land for a new world",
    "Day 2 — laying down the first foundations",
    "Day 3 — the first little house goes up",
    "Day 4 — a second home, and a path between them",
    "Day 5 — raising the church at the center",
    "Day 6 — a market square forms by the church",
    "Day 7 — neighbours arrive, the lane grows",
    "Day 8 — a smithy and a granary open",
    "Day 9 — the well and the town hall",
    "Day 10 — the village is a proper town",
    "Day 11 — cobbling the main street",
    "Day 12 — the first big building rises",
    "Day 13 — shops line the avenue",
    "Day 14 — a second district breaks ground",
    "Day 15 — the town becomes a city",
    "Day 16 — towers begin to climb",
    "Day 17 — the skyline takes shape",
    "Day 18 — bridges and boulevards",
    "Day 19 — the city fills in block by block",
    "Day 20 — a skyline that started as bare dirt",
    "Day 21 — districts as far as you can see",
    "Day 22 — the city keeps reaching higher",
    "Day 23 — almost a metropolis",
    "Day 24 — from one cleared plot to a whole city",
]
CTA = "Follow the build — a new episode every day, same world"


def beat(day: int) -> str:
    if 1 <= day <= len(BEATS):
        return BEATS[day - 1]
    return f"Day {day} — the city keeps growing"


def _mood_cam(day: int) -> tuple[str, str]:
    # gentle day->dusk->night cycle = "days passing". cam=tour is the cinematic
    # sweep (wide overview -> pan/descend -> push-in on today's build -> pull back),
    # so every episode shows the whole world AND zooms to the new construction.
    mood = ["day", "day", "dusk", "night"][(day - 1) % 4]
    cam = "tour" if day % 5 else "flythrough"   # an occasional low flythrough for variety
    return mood, cam


def load_ledger() -> dict:
    if LEDGER.exists():
        return json.loads(LEDGER.read_text())
    return {"seed": SEED, "size": SIZE, "last_day": 0, "episodes": []}


def save_ledger(led: dict) -> None:
    POST.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(led, indent=2) + "\n")


def episode_paths(day: int) -> tuple[Path, Path]:
    master = OUT / f"village-day{day:02d}.mp4"
    post = POST / f"village-day{day:02d}.mp4"
    return master, post


def render_day(day: int, *, force: bool = False, stamp: str | None = None) -> dict:
    if day < 1 or day > MAX_DAY:
        raise SystemExit(f"day must be 1..{MAX_DAY} (the world completes at {MAX_DAY}); "
                         f"continue with a new saga seed for a second world.")
    mood, cam = _mood_cam(day)
    master, post = episode_paths(day)
    params = urlencode({"seed": SEED, "day": day, "mood": mood, "cam": cam,
                        "secs": SECONDS, "labels": 0, "hud": 0, "autostart": 1})

    if not master.exists() or force:
        cmd = [PY, str(HERE / "render_scene_offline.py"), SCENE, "--headed",
               "--seconds", str(SECONDS), "--fps", str(FPS), "--size", SIZE,
               "--params", params, "--name", master.stem]
        print(f"  render day {day} ({mood}) …")
        subprocess.run(cmd, cwd=HERE, check=True, env={**os.environ, "DISPLAY": ":0"})
    else:
        print(f"  master exists, skip render: {master.name}")

    # gate (best-effort) + compose with the day's narrative caption
    subprocess.run(["bash", str(HERE / "verify_postable.sh"), str(master)],
                   cwd=HERE, check=False)
    POST.mkdir(parents=True, exist_ok=True)
    subprocess.run([PY, str(HERE / "compose_clip.py"), str(master),
                    "--hook", beat(day), "--cta", CTA, "--brand", BRAND,
                    "--end-card", "2.5", "--out", str(post)], cwd=HERE, check=True)
    print(f"  >> episode ready: {post}")

    return {"day": day, "seed": SEED, "mood": mood, "cam": cam,
            "hook": beat(day), "master": str(master), "post": str(post),
            "rendered_at": stamp}


def _record(led: dict, ep: dict) -> None:
    led["episodes"] = [e for e in led.get("episodes", []) if e["day"] != ep["day"]]
    led["episodes"].append(ep)
    led["episodes"].sort(key=lambda e: e["day"])
    led["last_day"] = max(e["day"] for e in led["episodes"])
    save_ledger(led)


HASHTAGS = "#voxel #voxelart #gamedev #worldbuilding #procedural #threejs #satisfying #buildwithme"


def cmd_manifest(args) -> int:
    """Emit a posting-ready manifest for every rendered episode (caption + order).

    Brand stays OUT of the caption (it is already large in-media in the clip) —
    per the LuxePrompting brand policy (brand in media, never in caption/link)."""
    led = load_ledger()
    eps = led.get("episodes", [])
    if not eps:
        print("no episodes rendered yet — run `voxel_saga.py run --days N` first")
        return 0
    md = ["# Voxel Saga — posting manifest", "",
          "One episode per day, in order. Brand is burned into each clip; keep it",
          "out of the caption/links (spam/ban safety).", ""]
    jsonl = []
    for e in eps:
        cap = f"{e['hook']}\n\n{CTA}\n\n{HASHTAGS}"
        md += [f"## Day {e['day']:02d}  →  `{Path(e['post']).name}`",
               "```", cap, "```", ""]
        jsonl.append(json.dumps({"day": e["day"], "file": e["post"],
                                 "caption": cap, "hashtags": HASHTAGS}))
    POST.mkdir(parents=True, exist_ok=True)
    (POST / "posting_manifest.md").write_text("\n".join(md))
    (POST / "posting_manifest.jsonl").write_text("\n".join(jsonl) + "\n")
    print(f"wrote posting manifest for {len(eps)} episodes -> {POST/'posting_manifest.md'}")
    return 0


def cmd_status(args) -> int:
    led = load_ledger()
    print(f"saga seed={led['seed']}  size={led.get('size', SIZE)}  "
          f"last rendered day={led['last_day']}  (next: day {led['last_day'] + 1})")
    for e in led.get("episodes", []):
        print(f"  day {e['day']:2d}  {e['mood']:5s}  {e['hook']}")
        print(f"           {e['post']}")
    if led["last_day"] >= MAX_DAY:
        print(f"  ** world complete at day {MAX_DAY}; start a new seed for a second world **")
    return 0


def cmd_plan(args) -> int:
    from_, to = _parse_days(args.days)
    for d in range(from_, to + 1):
        m, c = _mood_cam(d)
        print(f"  day {d:2d}  {m:5s}/{c:7s}  {beat(d)}")
    return 0


def cmd_render(args) -> int:
    led = load_ledger()
    ep = render_day(args.day, force=args.force, stamp=args.stamp)
    _record(led, ep)
    return 0


def cmd_next(args) -> int:
    led = load_ledger()
    nxt = led["last_day"] + 1
    if nxt > MAX_DAY:
        print(f"world complete at day {MAX_DAY}. Start a new saga seed for world #2.")
        return 0
    ep = render_day(nxt, stamp=args.stamp)
    _record(led, ep)
    return 0


def cmd_run(args) -> int:
    led = load_ledger()
    start = led["last_day"] + 1
    for d in range(start, min(MAX_DAY, start + args.days - 1) + 1):
        ep = render_day(d, stamp=args.stamp)
        _record(led, ep)
    return 0


def _parse_days(spec: str) -> tuple[int, int]:
    if "-" in spec:
        a, b = spec.split("-", 1)
        return int(a), int(b)
    return int(spec), int(spec)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stamp", default=None, help="optional ISO timestamp to record")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(func=cmd_status)
    sub.add_parser("manifest").set_defaults(func=cmd_manifest)
    pl = sub.add_parser("plan"); pl.add_argument("--days", default="1-15"); pl.set_defaults(func=cmd_plan)
    rn = sub.add_parser("render"); rn.add_argument("--day", type=int, required=True)
    rn.add_argument("--force", action="store_true"); rn.set_defaults(func=cmd_render)
    nx = sub.add_parser("next"); nx.set_defaults(func=cmd_next)
    ru = sub.add_parser("run"); ru.add_argument("--days", type=int, default=3); ru.set_defaults(func=cmd_run)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
