#!/bin/bash
# Sequential offline master renders — one Chrome at a time (host RAM etiquette).
# Each frame is computed offline (no realtime constraint), assembled at CFR 30fps.
cd "$(dirname "$0")"
PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
FF=$(ls ~/.cache/ms-playwright/ffmpeg-*/ffmpeg-linux | tail -1)
LOG=output/masters_queue.log
: > "$LOG"

render() {
  echo "=== $5 ($(date +%H:%M:%S)) ===" | tee -a "$LOG"
  $PY render_scene_offline.py "$1" --seconds "$2" --fps 30 --size 720x1280 \
      --params "$3&seed=42$4" --name "$5" >> "$LOG" 2>&1
  kept=$($FF -i "output/$5.mp4" -vf mpdecimate -an -f null - 2>&1 | grep -oP 'frame=\s*\K[0-9]+' | tail -1)
  total=$(( ${2%.*} * 30 ))
  echo "    $5: unique-ish $kept/$total frames" | tee -a "$LOG"
}

render scenes/black-hole-lensing.html 62 "mode=edge&cam=orbit&quality=1.2"     ""                 master-blackhole-edge-orbit
render scenes/space-battle-3d.html    75 "scenario=broadside&cam=turret"       "&intensity=1.3"   master-spacebattle-broadside-turret
render scenes/raytrace-spheres.html   62 "mode=chrome&cam=orbit&quality=1.2"   ""                 master-raytrace-chrome-orbit
render scenes/liquid-metal.html       62 "mode=mercury&cam=orbit&quality=1.2"  ""                 master-liquidmetal-mercury-orbit
render scenes/cloud-flythrough.html   62 "mode=sunset&cam=low&quality=1.1"     ""                 master-clouds-sunset-low

echo "=== queue done ($(date +%H:%M:%S)) ===" | tee -a "$LOG"
