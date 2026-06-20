#!/bin/bash
# The public-quality gate for any clip headed to social.
# STUTTER = any frozen run >= 0.3s (freezedetect) — realtime-capture lag shows
# up as long frozen stretches; slow-but-smooth offline content does not.
# Unique-frame ratio (mpdecimate) is reported as info: low ratio + zero
# freezes simply means slow-moving content.
# Usage: ./verify_postable.sh output/master-foo.mp4 [more.mp4 ...]
set -u
FF=$(ls ~/.cache/ms-playwright/ffmpeg-*/ffmpeg-linux 2>/dev/null | tail -1)
[ -z "$FF" ] && FF=$(command -v ffmpeg || echo ~/.local/share/aidr-tools/ffmpeg)
fail=0
for f in "$@"; do
  if [ ! -f "$f" ]; then echo "✗ $f: missing"; fail=1; continue; fi
  info=$("$FF" -i "$f" 2>&1)
  dur=$(echo "$info" | grep -oP 'Duration: \K[0-9:.]+' | head -1)
  res=$(echo "$info" | grep -oP '\d{3,4}x\d{3,4}' | head -1)
  fps=$(echo "$info" | grep -oP '[0-9.]+(?= fps)' | head -1)
  secs=$(echo "$dur" | awk -F: '{print ($1*3600+$2*60+$3)}')
  total=$(awk "BEGIN{printf \"%d\", $secs*$fps}")
  freezes=$("$FF" -i "$f" -vf "freezedetect=n=-60dB:d=0.3" -an -f null - 2>&1 | grep -c freeze_start)
  kept=$("$FF" -i "$f" -vf mpdecimate -an -f null - 2>&1 | grep -oP 'frame=\s*\K[0-9]+' | tail -1)
  vol=$("$FF" -i "$f" -af volumedetect -f null - 2>&1 | grep -oP 'mean_volume: \K[-0-9.]+' | head -1)
  ratio=$(awk "BEGIN{printf \"%d\", 100*$kept/$total}")
  verdict="OK"
  [ "$freezes" -gt 0 ] && { verdict="STUTTER (${freezes} frozen runs ≥0.3s — use render_scene_offline.py)"; fail=1; }
  silent=$(awk "BEGIN{print ($vol < -60) ? 1 : 0}")
  [ "$silent" = "1" ] && { verdict="$verdict + SILENT (${vol} dB)"; fail=1; }
  echo "$([ "$verdict" = "OK" ] && echo ✓ || echo ✗) $(basename "$f"): ${dur} ${res}@${fps} · ${freezes} freezes · ${ratio}% unique (info) · ${vol} dB → $verdict"
done
exit $fail
