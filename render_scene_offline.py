#!/usr/bin/env python3
"""Offline (non-realtime) renderer — the fix for stuttery realtime captures.

Realtime canvas capture duplicates frames whenever the scene renders slower
than the recording fps (software GPU + encoder share the CPU), baking judder
into the file. This renderer instead drives the scene frame-by-frame through
the `?fixedstep=1` + `window.__tick(dt)` hook: every frame gets as long as it
needs to compute, then FFmpeg assembles them at a perfect constant frame rate.
Audio is captured in a separate lightweight realtime pass (tiny canvas, scene
runs at full speed) and muxed in.

Requires the scene to support fixedstep (space-battle-3d, raytrace-spheres,
liquid-metal, black-hole-lensing, cloud-flythrough; see CLAUDE.md to add it).

  PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
  $PY render_scene_offline.py scenes/black-hole-lensing.html --seconds 75 \
      --fps 30 --size 720x1280 --params "mode=edge&cam=orbit&seed=42&quality=1.2" \
      --name master-blackhole-edge-orbit
"""

import argparse
import base64
import shutil
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

import record_scene as rs

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene")
    ap.add_argument("--seconds", type=float, default=20)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--size", default="720x1280")
    ap.add_argument("--params", default="")
    ap.add_argument("--name", default=None)
    ap.add_argument("--out", default=str(HERE / "output"))
    ap.add_argument("--no-audio", action="store_true", help="skip the audio pass")
    ap.add_argument("--keep-frames", action="store_true")
    ap.add_argument("--headed", action="store_true",
                    help="render on the real GPU/display (DISPLAY=:0) — needed for HQ shaders; "
                         "frame-stepping is rAF-independent so there is no judder")
    args = ap.parse_args()

    w, h = rs.parse_size(args.size)
    outdir = Path(args.out); outdir.mkdir(parents=True, exist_ok=True)
    scene_path = Path(args.scene).resolve()
    if not scene_path.exists():
        sys.exit(f"scene not found: {scene_path}")

    qs = [p for p in (args.params or "").split("&") if p and not p.startswith("fixedstep=")]
    if not any(p.startswith("hud=") for p in qs):
        qs.append("hud=0")
    if not any(p.startswith("autostart=") for p in qs):
        qs.append("autostart=1")
    base_params = "&".join(qs)
    url = scene_path.as_uri() + "?" + base_params + "&fixedstep=1"

    name = args.name or f"offline-{scene_path.stem}-{time.strftime('%Y%m%d-%H%M%S')}"
    frames_dir = outdir / f".frames-{name}"
    frames_dir.mkdir(exist_ok=True)
    total = int(args.seconds * args.fps)
    dt = 1.0 / args.fps

    console_errors = []
    print(f"▶ offline {url}\n  {w}x{h} · {total} frames @ {args.fps}fps")
    t0 = time.time()
    with sync_playwright() as p:
        browser = rs.launch(p, headed=args.headed)
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        page.goto(url)
        page.wait_for_function("window.__READY__ === true || !!window.__FATAL__", timeout=25_000)
        fatal = page.evaluate("window.__FATAL__ || null")
        if fatal:
            sys.exit(f"✗ scene reported fatal: {fatal}")
        if not page.evaluate("typeof window.__tick === 'function'"):
            sys.exit("✗ scene has no window.__tick — it does not support fixedstep rendering")
        page.evaluate("window.__start && window.__start()")
        page.evaluate(f"window.__tick({dt})")  # warm first frame

        for i in range(total):
            data = page.evaluate(
                f"(function(){{window.__tick({dt});"
                "return document.querySelector('canvas').toDataURL('image/jpeg',0.93);})()")
            (frames_dir / f"f{i:05d}.jpg").write_bytes(base64.b64decode(data.split(",", 1)[1]))
            if i % 150 == 0 and i:
                rate = i / (time.time() - t0)
                eta = (total - i) / max(rate, .01)
                print(f"  frame {i}/{total} · {rate:.1f} fps render · ETA {eta/60:.1f} min", flush=True)
        ctx.close(); browser.close()
    print(f"  {total} frames in {(time.time()-t0)/60:.1f} min")
    if console_errors:
        print("  console errors:\n   " + "\n   ".join(console_errors[:6]))

    ff = rs.find_ffmpeg()
    if not ff:
        sys.exit("✗ no ffmpeg found")
    video_only = outdir / f"{name}-video.mp4"
    r = subprocess.run(
        [ff, "-y", "-framerate", str(args.fps), "-i", str(frames_dir / "f%05d.jpg"),
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(video_only)],
        capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"✗ ffmpeg assembly failed: {r.stderr.strip().splitlines()[-1] if r.stderr else '?'}")

    final = outdir / f"{name}.mp4"
    if args.no_audio:
        shutil.move(video_only, final)
    else:
        print("  audio pass (realtime, tiny canvas)…", flush=True)
        aud_name = f"{name}-audpass"
        r = subprocess.run(
            [sys.executable, str(HERE / "record_scene.py"), str(scene_path),
             "--seconds", str(args.seconds + 0.5), "--size", "200x356",
             "--params", base_params, "--name", aud_name],
            cwd=HERE, capture_output=True, text=True)
        aud_mp4 = outdir / f"{aud_name}.mp4"
        if r.returncode != 0 or not aud_mp4.exists():
            print("  ⚠ audio pass failed — shipping video-only")
            shutil.move(video_only, final)
        else:
            r = subprocess.run(
                [ff, "-y", "-i", str(video_only), "-i", str(aud_mp4),
                 "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "copy",
                 "-movflags", "+faststart", "-shortest", str(final)],
                capture_output=True, text=True)
            if r.returncode != 0:
                print("  ⚠ mux failed — shipping video-only")
                shutil.move(video_only, final)
            else:
                video_only.unlink()
            aud_mp4.unlink(missing_ok=True)
            for leftover in outdir.glob(f"{aud_name}*.webm"):
                leftover.unlink()
    if not args.keep_frames:
        shutil.rmtree(frames_dir, ignore_errors=True)

    info = subprocess.run([ff, "-i", str(final), "-af", "volumedetect", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    streams = "\n   ".join(l.strip() for l in info.splitlines() if "Stream #" in l or "mean_volume" in l or "Duration" in l)
    print(f"✓ {final}\n   {streams}")


if __name__ == "__main__":
    main()
