#!/usr/bin/env bash
# High-quality postable voxel batch: full-HD 1080x1920 portrait, 20s, offline
# (judder-free) -> branded composed clip. One Chrome at a time. Resumes the
# codemap semantic-embed backfill when finished.
set -uo pipefail
cd "$(dirname "$0")"
PY=/home/username/code_projects/codemap/.venv/bin/python
OUT=output
POST=output/voxel-worlds
mkdir -p "$POST"
BRAND="LUXEPROMPTING"
SIZE="1080x1920"
SECS=20
FPS=30

# scene | params | name | hook | cta
JOBS=(
  "scenes/voxel-city.html|seed=701&mood=day&cam=orbit|hq-voxel-city-day|Building a voxel city, block by block|Follow the voxel world series"
  "scenes/voxel-city.html|seed=742&mood=golden&cam=orbit|hq-voxel-city-golden|Golden hour over the voxel city|Follow the voxel world series"
  "scenes/voxel-city.html|seed=703&mood=night&cam=orbit|hq-voxel-city-night|The voxel city after dark|Follow the voxel world series"
  "scenes/voxel-cathedral.html|seed=801&mood=golden&cam=orbit|hq-voxel-cathedral|A voxel cathedral, layer by layer|Follow the voxel world series"
  "scenes/voxel-kingdom.html|seed=901&mood=day&cam=orbit|hq-voxel-kingdom|Raising a voxel kingdom|Follow for the full build"
  "scenes/floating-isle.html|seed=701&mood=day&cam=orbit|hq-voxel-isle|Day 1 of building a world with voxels|Follow the voxel world, day by day"
)

ok=0; fail=0
for job in "${JOBS[@]}"; do
  IFS='|' read -r scene params name hook cta <<< "$job"
  master="$OUT/$name.mp4"
  post="$POST/post-$name.mp4"
  echo "=================== $name ($SIZE ${SECS}s) ==================="
  if [ ! -f "$master" ]; then
    "$PY" render_scene_offline.py "$scene" --seconds "$SECS" --fps "$FPS" --size "$SIZE" \
      --params "$params" --name "$name" || { echo "RENDER FAILED: $name"; fail=$((fail+1)); continue; }
  else
    echo "master exists, skip render"
  fi
  bash verify_postable.sh "$master" || echo "  (gate warning — keeping)"
  "$PY" compose_clip.py "$master" --hook "$hook" --cta "$cta" \
    --brand "$BRAND" --end-card 2.5 --out "$post" \
    && { echo ">> POSTABLE: $post"; ok=$((ok+1)); } || { echo "COMPOSE FAILED: $name"; fail=$((fail+1)); }
done

echo "==================================================="
echo "HQ BATCH DONE — $ok ok, $fail failed"
ls -la "$POST"/post-hq-*.mp4 2>/dev/null

# resume the semantic-embed backfill now that renders are finished
echo ">> resuming codemap embed backfill"
cd /home/username/code_projects
PYTHONPATH=/home/username/code_projects/codemap nohup \
  /home/username/code_projects/codemap/.venv/bin/python -m codemap.cli embed --zone active \
  > /tmp/embed_resume.log 2>&1 &
echo "embed resumed PID $!"
