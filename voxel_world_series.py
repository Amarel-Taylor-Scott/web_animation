#!/usr/bin/env python3
"""Parametric "Day N of building a world with voxels" series.

This is a thin planner/runner on top of the existing deterministic voxel scenes.
It keeps the public hook stable while moving through a world-build arc:

  terrain -> settlement -> skyline -> landmark

Examples:

  PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
  $PY voxel_world_series.py list --days 1-8
  $PY voxel_world_series.py calendar --days 1-24 --out voxel_world_masters.json
  $PY voxel_world_series.py render --day 1 --compose
  $PY voxel_world_series.py run --days 1-7
  $PY voxel_world_series.py status --days 1-40
  $PY voxel_world_series.py metadata --days 1-40
  $PY voxel_world_series.py compose --days 1-24
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
POST_DIR = OUT / "voxel-worlds"
DEFAULT_SIZE = "720x1280"
DEFAULT_FPS = 30
DEFAULT_BRAND = "LUXEPROMPTING"
MAX_ARC_DAY = 40
DEFAULT_HASHTAGS = "#voxels #gamedev #worldbuilding #procedural #threejs #indiedev"


@dataclass(frozen=True)
class WorldDay:
    day: int
    arc_day: int
    stage: str
    scene: str
    seconds: float
    fps: int
    size: str
    params: dict[str, str | int | float]
    name: str
    hook: str
    cta: str

    @property
    def query(self) -> str:
        return urlencode({k: str(v) for k, v in self.params.items()})

    @property
    def master(self) -> Path:
        return OUT / f"{self.name}.mp4"

    @property
    def post(self) -> Path:
        return POST_DIR / f"post-{self.name.removeprefix('master-')}.mp4"

    def as_shot(self) -> dict:
        return {
            "name": self.name,
            "scene": self.scene,
            "seconds": self.seconds,
            "fps": self.fps,
            "size": self.size,
            "params": self.query,
            "hook": self.hook,
            "cta": self.cta,
            "series": "voxel-world",
            "day": self.day,
            "arc_day": self.arc_day,
            "stage": self.stage,
        }


def parse_days(value: str) -> list[int]:
    days: list[int] = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = [int(x.strip()) for x in part.split("-", 1)]
            step = 1 if a <= b else -1
            days.extend(range(a, b + step, step))
        else:
            days.append(int(part))
    if not days:
        raise ValueError("no days selected")
    if any(d < 1 for d in days):
        raise ValueError("days are 1-based")
    return days


def _rot(values: list[str], day: int) -> str:
    return values[(day - 1) % len(values)]


def world_day(day: int, *, seed_base: int = 700, size: str = DEFAULT_SIZE,
              fps: int = DEFAULT_FPS) -> WorldDay:
    """Return the deterministic scene/params for a public series day.

    Days beyond the 40-day arc repeat the same arc with a new seed epoch, so the
    series can run indefinitely without changing the hook format.
    """
    if day < 1:
        raise ValueError("day must be >= 1")

    epoch = (day - 1) // MAX_ARC_DAY
    arc_day = ((day - 1) % MAX_ARC_DAY) + 1
    seed = seed_base + epoch * 1000 + arc_day
    hook = f"Day {day} of building a world with voxels"
    cta = "Follow the voxel world, day by day"

    common = {"seed": seed, "buildspeed": 1, "labels": 0, "hud": 0, "autostart": 1}

    if arc_day <= 6:
        moods = ["day", "golden", "night", "golden", "day", "night"]
        cams = ["orbit", "meadow", "under", "orbit", "meadow", "orbit"]
        params = {**common, "mood": moods[arc_day - 1], "cam": cams[arc_day - 1]}
        return WorldDay(
            day=day,
            arc_day=arc_day,
            stage="terrain",
            scene="scenes/floating-isle.html",
            seconds=60.0,
            fps=fps,
            size=size,
            params=params,
            name=f"master-voxel-world-day{day:02d}",
            hook=hook,
            cta=cta,
        )

    if arc_day <= 20:
        local_day = arc_day - 6
        params = {
            **common,
            "day": local_day,
            "mood": _rot(["day", "dusk", "night"], local_day),
            "cam": "street" if local_day % 6 == 0 else "orbit",
        }
        return WorldDay(
            day=day,
            arc_day=arc_day,
            stage="settlement",
            scene="scenes/voxel-kingdom.html",
            seconds=44.0,
            fps=fps,
            size=size,
            params=params,
            name=f"master-voxel-world-day{day:02d}",
            hook=hook,
            cta=cta,
        )

    if arc_day <= 34:
        local_day = round((arc_day - 20) * 40 / 14)
        params = {
            **common,
            "day": max(1, min(40, local_day)),
            "mood": _rot(["day", "dusk", "night"], arc_day),
            "cam": "aerial" if arc_day % 5 == 0 else "orbit",
        }
        return WorldDay(
            day=day,
            arc_day=arc_day,
            stage="skyline",
            scene="scenes/voxel-city.html",
            seconds=44.0,
            fps=fps,
            size=size,
            params=params,
            name=f"master-voxel-world-day{day:02d}",
            hook=hook,
            cta=cta,
        )

    local = arc_day - 34
    params = {
        **common,
        "mood": _rot(["dawn", "candlelight", "moonlit"], local),
        "cam": _rot(["orbit", "nave", "rose"], local),
    }
    return WorldDay(
        day=day,
        arc_day=arc_day,
        stage="landmark",
        scene="scenes/voxel-cathedral.html",
        seconds=64.0,
        fps=fps,
        size=size,
        params=params,
        name=f"master-voxel-world-day{day:02d}",
        hook=hook,
        cta=cta,
    )


def calendar(days: list[int], *, seed_base: int, size: str, fps: int) -> list[dict]:
    return [world_day(d, seed_base=seed_base, size=size, fps=fps).as_shot() for d in days]


def print_list(days: list[int], *, seed_base: int, size: str, fps: int) -> None:
    print(f"{'day':>4}  {'stage':10s}  {'scene':26s}  params")
    print("-" * 90)
    for day in days:
        spec = world_day(day, seed_base=seed_base, size=size, fps=fps)
        print(f"{spec.day:4d}  {spec.stage:10s}  {spec.scene:26s}  {spec.query}")


def write_calendar(args) -> int:
    days = parse_days(args.days)
    shots = calendar(days, seed_base=args.seed_base, size=args.size, fps=args.fps)
    out = Path(args.out)
    if not out.is_absolute():
        out = HERE / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(shots, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(shots)} voxel-world shots -> {out}")
    return 0


def render_one(spec: WorldDay, *, force: bool = False) -> None:
    if spec.master.exists() and not force:
        print(f"exists, skip render: {spec.master}")
        return
    cmd = [
        sys.executable,
        str(HERE / "render_scene_offline.py"),
        spec.scene,
        "--seconds",
        str(spec.seconds),
        "--fps",
        str(spec.fps),
        "--size",
        spec.size,
        "--params",
        spec.query,
        "--name",
        spec.name,
    ]
    subprocess.run(cmd, cwd=HERE, check=True)


def gate_one(spec: WorldDay) -> bool:
    if not spec.master.exists():
        print(f"missing, cannot gate: {spec.master}")
        return False
    r = subprocess.run(
        ["bash", str(HERE / "verify_postable.sh"), str(spec.master)],
        cwd=HERE,
        capture_output=True,
        text=True,
    )
    text = (r.stdout or r.stderr or "").strip()
    if text:
        print(text)
    return r.returncode == 0


def compose_one(spec: WorldDay, *, brand: str, end_card: float, force: bool = False) -> None:
    if not spec.master.exists():
        raise FileNotFoundError(f"missing master: {spec.master}")
    POST_DIR.mkdir(parents=True, exist_ok=True)
    if spec.post.exists() and not force:
        print(f"exists, skip compose: {spec.post}")
        return
    cmd = [
        sys.executable,
        str(HERE / "compose_clip.py"),
        str(spec.master),
        "--hook",
        spec.hook,
        "--cta",
        spec.cta,
        "--brand",
        brand,
        "--end-card",
        str(end_card),
        "--out",
        str(spec.post),
    ]
    subprocess.run(cmd, cwd=HERE, check=True)


def status_rows(days: list[int], *, seed_base: int, size: str, fps: int) -> list[dict]:
    rows = []
    for day in days:
        spec = world_day(day, seed_base=seed_base, size=size, fps=fps)
        rows.append({
            "day": spec.day,
            "stage": spec.stage,
            "scene": spec.scene,
            "master": str(spec.master.relative_to(HERE)),
            "master_status": "ready" if spec.master.exists() else "missing",
            "post": str(spec.post.relative_to(HERE)),
            "post_status": "ready" if spec.post.exists() else "missing",
        })
    return rows


def metadata_row(spec: WorldDay) -> dict:
    title = spec.hook
    caption = f"{spec.hook}. {spec.cta}.\n\n{DEFAULT_HASHTAGS}"
    return {
        "series": "voxel-world",
        "day": spec.day,
        "arc_day": spec.arc_day,
        "stage": spec.stage,
        "title": title,
        "hook": spec.hook,
        "cta": spec.cta,
        "caption": caption,
        "hashtags": DEFAULT_HASHTAGS,
        "scene": spec.scene,
        "params": spec.query,
        "master": str(spec.master.relative_to(HERE)),
        "post": str(spec.post.relative_to(HERE)),
    }


def cmd_list(args) -> int:
    print_list(parse_days(args.days), seed_base=args.seed_base, size=args.size, fps=args.fps)
    return 0


def cmd_day(args) -> int:
    spec = world_day(args.day, seed_base=args.seed_base, size=args.size, fps=args.fps)
    print(json.dumps(spec.as_shot(), indent=2))
    return 0


def cmd_render(args) -> int:
    spec = world_day(args.day, seed_base=args.seed_base, size=args.size, fps=args.fps)
    render_one(spec, force=args.force)
    if args.gate and not gate_one(spec):
        return 1
    if args.compose:
        compose_one(spec, brand=args.brand, end_card=args.end_card, force=args.force)
    return 0


def cmd_run(args) -> int:
    failed: list[str] = []
    for day in parse_days(args.days):
        spec = world_day(day, seed_base=args.seed_base, size=args.size, fps=args.fps)
        print(f"\n== day {spec.day}: {spec.stage} · {spec.scene} ==")
        try:
            render_one(spec, force=args.force)
            if not args.skip_gate and not gate_one(spec):
                failed.append(f"day {spec.day} gate")
                continue
            compose_one(spec, brand=args.brand, end_card=args.end_card, force=args.force)
        except Exception as exc:
            failed.append(f"day {spec.day}: {type(exc).__name__}: {exc}")
            print(f"failed: {failed[-1]}")
    if failed:
        print("\nfailed:")
        for item in failed:
            print(f"  {item}")
        return 1
    return 0


def cmd_compose(args) -> int:
    for day in parse_days(args.days):
        spec = world_day(day, seed_base=args.seed_base, size=args.size, fps=args.fps)
        compose_one(spec, brand=args.brand, end_card=args.end_card, force=args.force)
    return 0


def cmd_status(args) -> int:
    rows = status_rows(parse_days(args.days), seed_base=args.seed_base, size=args.size, fps=args.fps)
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    print(f"{'day':>4}  {'stage':10s}  {'master':8s}  {'post':8s}  path")
    print("-" * 86)
    for row in rows:
        marker = row["post"] if row["post_status"] == "ready" else row["master"]
        print(f"{row['day']:4d}  {row['stage']:10s}  {row['master_status']:8s}  {row['post_status']:8s}  {marker}")
    ready = sum(1 for r in rows if r["post_status"] == "ready")
    masters = sum(1 for r in rows if r["master_status"] == "ready")
    print(f"\n{ready}/{len(rows)} postables ready · {masters}/{len(rows)} masters ready")
    return 0


def cmd_metadata(args) -> int:
    rows = [
        metadata_row(world_day(day, seed_base=args.seed_base, size=args.size, fps=args.fps))
        for day in parse_days(args.days)
    ]
    out = Path(args.out)
    if not out.is_absolute():
        out = HERE / out
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.format == "csv":
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    else:
        with out.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=True) + "\n")
    print(f"wrote {len(rows)} metadata rows -> {out}")
    return 0


def cmd_shot(args) -> int:
    spec = world_day(args.day, seed_base=args.seed_base, size=args.size, fps=args.fps)
    cmd = [
        sys.executable,
        str(HERE / "record_scene.py"),
        spec.scene,
        "--shot-only",
        "--size",
        args.shot_size,
        "--params",
        spec.query,
    ]
    if args.headed:
        cmd.append("--headed")
    subprocess.run(cmd, cwd=HERE, check=True)
    return 0


def add_common(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--seed-base", type=int, default=700)
    ap.add_argument("--size", default=DEFAULT_SIZE)
    ap.add_argument("--fps", type=int, default=DEFAULT_FPS)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="show the day -> scene/params map")
    p.add_argument("--days", default="1-40")
    add_common(p)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("day", help="print one day as JSON")
    p.add_argument("day", type=int)
    add_common(p)
    p.set_defaults(func=cmd_day)

    p = sub.add_parser("calendar", help="write a batch_render_offline-compatible JSON calendar")
    p.add_argument("--days", default="1-40")
    p.add_argument("--out", default="voxel_world_masters.json")
    add_common(p)
    p.set_defaults(func=write_calendar)

    p = sub.add_parser("render", help="render one day, optionally composing the postable")
    p.add_argument("--day", type=int, required=True)
    p.add_argument("--compose", action="store_true")
    p.add_argument("--gate", action="store_true", help="run verify_postable.sh before composing")
    p.add_argument("--brand", default=DEFAULT_BRAND)
    p.add_argument("--end-card", type=float, default=3.0)
    p.add_argument("--force", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("run", help="render, gate, and compose a range of days")
    p.add_argument("--days", default="1-40")
    p.add_argument("--brand", default=DEFAULT_BRAND)
    p.add_argument("--end-card", type=float, default=3.0)
    p.add_argument("--skip-gate", action="store_true")
    p.add_argument("--force", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("compose", help="compose already-rendered masters into postables")
    p.add_argument("--days", default="1-40")
    p.add_argument("--brand", default=DEFAULT_BRAND)
    p.add_argument("--end-card", type=float, default=3.0)
    p.add_argument("--force", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_compose)

    p = sub.add_parser("status", help="show which masters/postables exist")
    p.add_argument("--days", default="1-40")
    p.add_argument("--json", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("metadata", help="write posting metadata for a day range")
    p.add_argument("--days", default="1-40")
    p.add_argument("--out", default=str(POST_DIR / "manifest.jsonl"))
    p.add_argument("--format", choices=["jsonl", "csv"], default="jsonl")
    add_common(p)
    p.set_defaults(func=cmd_metadata)

    p = sub.add_parser("shot", help="quick browser screenshot smoke test for a day")
    p.add_argument("--day", type=int, required=True)
    p.add_argument("--shot-size", default="landscape")
    p.add_argument("--headed", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_shot)

    args = ap.parse_args(argv)
    try:
        return args.func(args)
    except subprocess.CalledProcessError as exc:
        cmd = " ".join(str(x) for x in exc.cmd[:4])
        print(f"failed ({exc.returncode}): {cmd} ...", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
