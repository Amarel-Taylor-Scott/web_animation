#!/usr/bin/env bash
# Overnight 4K/60s voxel-saga render. Each episode ~60 min (GPU readback-bound),
# so the 12-episode arc is a multi-hour batch. Robust: continues past any single
# failed episode; writes the posting manifest at the end. Episodes land one by
# one in output/voxel-saga/village-dayNN.mp4 so they can be reviewed as they go.
set -uo pipefail
cd /home/username/code_projects
PY=/home/username/code_projects/codemap/.venv/bin/python
echo "=== 4K/60s voxel series START $(date) ==="
for d in $(seq 1 12); do
  echo ">>> [$(date +%H:%M)] day $d — rendering 4K/60s episode…"
  DISPLAY=:0 $PY repos/web_animation/voxel_saga.py render --day "$d" 2>&1 | tail -4 \
    || echo "!!! day $d FAILED — continuing"
  n=$(ls repos/web_animation/output/voxel-saga/village-day*.mp4 2>/dev/null | wc -l)
  echo ">>> [$(date +%H:%M)] day $d finished. episodes ready: $n"
done
$PY repos/web_animation/voxel_saga.py manifest 2>&1 || true
echo "=== 4K SERIES DONE $(date) ==="
ls -la repos/web_animation/output/voxel-saga/village-day*.mp4 2>/dev/null
