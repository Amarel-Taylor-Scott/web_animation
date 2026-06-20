#!/usr/bin/env python3
"""Run a calendar of shots through record_scene.py — the variations factory.

One scene file x parameter bags = a content series. Define shots in shots.json
(or pass another calendar path), run this once, come back to a folder of videos.

  .venv-or-image_gen_v1-python batch_record.py [shots.json]

Shot fields: scene (required), params, seconds (20), size (portrait), name (auto).
Already-recorded names (output/<name>.mp4 exists) are skipped, so reruns only do
new/failed work. Shots run sequentially — one Chrome at a time on this host.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    calendar = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "shots.json"
    shots = json.loads(calendar.read_text())
    out = HERE / "output"
    done = failed = skipped = 0
    fails = []
    sleep_s = float(os.environ.get("BATCH_SLEEP", "2"))
    quiet = os.environ.get("BATCH_QUIET") == "1"
    log_path = out / f"{calendar.stem}.log"
    for i, s in enumerate(shots, 1):
        name = s.get("name") or f"shot{i:02d}"
        if (out / f"{name}.mp4").exists():
            print(f"[{i}/{len(shots)}] {name} — exists, skip")
            skipped += 1
            continue
        cmd = [sys.executable, str(HERE / "record_scene.py"), s["scene"],
               "--seconds", str(s.get("seconds", 20)),
               "--size", s.get("size", "portrait"),
               "--params", s.get("params", ""),
               "--name", name]
        if s.get("fps"):
            cmd += ["--fps", str(s["fps"])]  # 30 for heavy scenes: matches what they can render
        print(f"[{i}/{len(shots)}] {name}: {s['scene']} ?{s.get('params','')}")
        if quiet:
            r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
            with log_path.open("a", encoding="utf-8") as log:
                log.write(f"\n\n===== {name} =====\n")
                log.write(r.stdout)
                log.write(r.stderr)
            if r.returncode == 0:
                print(f"  ✓ {name}")
            else:
                tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-6:]
                print("  ✗ " + name + "\n    " + "\n    ".join(tail))
        else:
            r = subprocess.run(cmd, cwd=HERE)
        if r.returncode == 0:
            done += 1
        else:
            failed += 1
            fails.append(name)
            print(f"  ✗ {name} failed (exit {r.returncode})")
        if sleep_s > 0:
            time.sleep(sleep_s)  # let Chrome fully exit — RAM etiquette on this host
    print(f"\n{done} recorded · {skipped} skipped · {failed} failed"
          + (f" → {', '.join(fails)}" if fails else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
