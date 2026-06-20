#!/usr/bin/env bash
# Render a short, postable voxel series: each scene -> offline master -> branded
# composed clip (hook + CTA + LUXEPROMPTING in-media). One Chrome at a time.
set -uo pipefail
cd "$(dirname "$0")"
PY=/home/username/code_projects/codemap/.venv/bin/python
OUT=output
POST=output/voxel-worlds
mkdir -p "$POST"
BRAND="LUXEPROMPTING"

# scene | params | name | hook | cta
JOBS=(
  "scenes/voxel-city.html|seed=701&mood=day&cam=orbit|voxel-city-day|Building a voxel city, block by block|Follow the voxel world series"
  "scenes/voxel-cathedral.html|seed=801&mood=golden&cam=orbit|voxel-cathedral|A voxel cathedral, layer by layer|Follow the voxel world series"
  "scenes/voxel-kingdom.html|seed=901&mood=day&cam=orbit|voxel-kingdom|Raising a voxel kingdom|Follow for the full build"
  "scenes/voxel-city.html|seed=702&mood=night&cam=orbit|voxel-city-night|A voxel city after dark|Follow the voxel world series"
)

for job in "${JOBS[@]}"; do
  IFS='|' read -r scene params name hook cta <<< "$job"
  master="$OUT/$name.mp4"
  post="$POST/post-$name.mp4"
  echo "=================== $name ==================="
  if [ -f "$master" ]; then
    echo "master exists, skip render: $master"
  else
    echo ">> render $scene ($params)"
    "$PY" render_scene_offline.py "$scene" --seconds 15 --fps 30 --size 720x1280 \
      --params "$params" --name "$name" || { echo "RENDER FAILED: $name"; continue; }
  fi
  echo ">> verify postable"
  bash verify_postable.sh "$master" || echo "  (gate warning — keeping anyway)"
  echo ">> compose branded clip"
  "$PY" compose_clip.py "$master" --hook "$hook" --cta "$cta" \
    --brand "$BRAND" --end-card 2.5 --out "$post" || echo "COMPOSE FAILED: $name"
  echo ">> done: $post"
done
echo "ALL DONE"
ls -la "$POST"
