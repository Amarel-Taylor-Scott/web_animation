#!/usr/bin/env python3
"""Run a calendar of MASTERS through render_scene_offline.py — the offline
counterpart to batch_record.py. Skip-if-exists, sequential (one Chrome at a
time), and every finished clip is checked with verify_postable.sh.

  PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
  $PY batch_render_offline.py masters_v1.json

Shot fields: name, scene, seconds, fps (30), size (720x1280), params.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    calendar = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "masters_v1.json"
    shots = json.loads(calendar.read_text())
    out = HERE / "output"
    done = failed = skipped = gated = 0
    fails = []
    log_path = out / f"{calendar.stem}.log"
    for i, s in enumerate(shots, 1):
        name = s["name"]
        mp4 = out / f"{name}.mp4"
        if mp4.exists():
            print(f"[{i}/{len(shots)}] {name} — exists, skip")
            skipped += 1
            continue
        print(f"[{i}/{len(shots)}] {name}: {s['scene']} ?{s.get('params','')} ({time.strftime('%H:%M:%S')})", flush=True)
        cmd = [sys.executable, str(HERE / "render_scene_offline.py"), s["scene"],
               "--seconds", str(s.get("seconds", 60)),
               "--fps", str(s.get("fps", 30)),
               "--size", s.get("size", "720x1280"),
               "--params", s.get("params", ""),
               "--name", name]
        r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
        with log_path.open("a", encoding="utf-8") as log:
            log.write(f"\n\n===== {name} =====\n{r.stdout}{r.stderr}")
        if r.returncode != 0 or not mp4.exists():
            failed += 1
            fails.append(name)
            tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-4:]
            print("  ✗ " + name + "\n    " + "\n    ".join(tail))
            continue
        done += 1
        g = subprocess.run(["bash", str(HERE / "verify_postable.sh"), str(mp4)],
                           capture_output=True, text=True)
        print("  " + (g.stdout or g.stderr).strip(), flush=True)
        if g.returncode != 0:
            gated += 1
            fails.append(f"{name} (gate)")
    print(f"\n{done} rendered · {skipped} skipped · {failed} failed · {gated} gate-flagged"
          + (f" → {', '.join(fails)}" if fails else ""))
    sys.exit(1 if (failed or gated) else 0)


if __name__ == "__main__":
    main()
