#!/usr/bin/env python3
"""Record a scene HTML file to a social-ready video — including the scene's own audio.

The default "av" mode captures the WebGL canvas via canvas.captureStream() and taps
every WebAudio graph at its destination, so the generated music lands in the file
perfectly synced. DOM overlays (title card, HUD, ?brand= watermark) are NOT part of
the canvas — record with hud=0 (default here) and stamp branding in post, or use
--mode page (full-page capture, no audio).

Usage:
  .venv/bin/python record_scene.py scenes/marble-symphony.html --seconds 20
  .venv/bin/python record_scene.py scenes/marble-symphony.html --size portrait \
      --params "song=canon&seed=7" --seconds 30
  .venv/bin/python record_scene.py scenes/solar-system.html --shot-only   # QA screenshot

Works with the image_gen_v1 venv (playwright already installed):
  /home/username/code_projects/repos/image_gen_v1/.venv/bin/python record_scene.py ...
"""

import argparse
import base64
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent

SIZES = {
    "landscape": (1920, 1080),
    "portrait": (1080, 1920),
    "square": (1080, 1080),
}

CHROME_FLAGS = [
    "--autoplay-policy=no-user-gesture-required",  # WebAudio without a click
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",                 # software WebGL when no GPU (headless)
    "--hide-scrollbars",
    "--force-color-profile=srgb",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
]

# Injected before any page script. Taps every AudioContext at its destination and
# exposes __startCapture/__stopCapture which mux canvas + audio in a MediaRecorder.
CAPTURE_JS = r"""
(() => {
  const taps = new WeakMap();
  window.__tapStreams = [];
  const origConnect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (dest, ...rest) {
    try {
      if (dest && (dest instanceof AudioDestinationNode)) {
        const ctx = dest.context;
        let tap = taps.get(ctx);
        if (!tap) {
          tap = ctx.createMediaStreamDestination();
          taps.set(ctx, tap);
          window.__tapStreams.push(tap.stream);
        }
        origConnect.call(this, tap);
      }
    } catch (e) { /* capture is best-effort; never break the scene */ }
    return origConnect.call(this, dest, ...rest);
  };

  window.__capSeq = 0;
  window.__capDone = false;
  window.__capError = null;

  window.__startCapture = (fps, ms, videoBps) => {
    const canvas = document.querySelector('canvas');
    if (!canvas) { window.__capError = 'no <canvas> in scene'; window.__capDone = true; return false; }
    const stream = canvas.captureStream(fps);
    const tracks = (window.__tapStreams[0] || { getAudioTracks: () => [] }).getAudioTracks();
    if (tracks.length) stream.addTrack(tracks[0]);  // MediaRecorder uses one audio track
    let mime = '';
    for (const m of ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm']) {
      if (MediaRecorder.isTypeSupported(m)) { mime = m; break; }
    }
    const rec = new MediaRecorder(stream, {
      mimeType: mime || undefined,
      videoBitsPerSecond: videoBps,
      audioBitsPerSecond: 192000,
    });
    window.__rec = rec;
    rec.ondataavailable = (e) => {
      if (!e.data || !e.data.size) return;
      const seq = window.__capSeq++;
      e.data.arrayBuffer().then((buf) => {
        let bin = '';
        const bytes = new Uint8Array(buf);
        for (let i = 0; i < bytes.length; i += 0x8000) {
          bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
        }
        window.__pushChunk(seq, btoa(bin));
      });
    };
    rec.onstop = () => { setTimeout(() => { window.__capDone = true; }, 300); };
    rec.onerror = (e) => { window.__capError = String(e.error || e); window.__capDone = true; };
    rec.start(1000);  // 1s timeslice → ~1-2MB chunks
    setTimeout(() => { if (rec.state !== 'inactive') rec.stop(); }, ms);
    return true;
  };
})();
"""


def find_ffmpeg():
    for pat in (str(Path.home() / ".cache/ms-playwright/ffmpeg-*/ffmpeg-linux"),):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    local = Path.home() / ".local/share/aidr-tools/ffmpeg"
    if local.exists():
        return str(local)
    return shutil.which("ffmpeg")


def parse_size(s):
    if s in SIZES:
        return SIZES[s]
    m = re.fullmatch(r"(\d+)x(\d+)", s)
    if not m:
        sys.exit(f"--size must be one of {list(SIZES)} or WxH, got {s!r}")
    return int(m.group(1)), int(m.group(2))


def launch(p, headed):
    opts = dict(headless=not headed, args=CHROME_FLAGS)
    try:
        return p.chromium.launch(channel="chrome", **opts)
    except Exception as channel_error:
        for exe in (
            shutil.which("chromium"),
            shutil.which("chromium-browser"),
            shutil.which("google-chrome"),
            "/snap/bin/chromium",
            "/usr/bin/google-chrome",
        ):
            if not exe or not Path(exe).exists():
                continue
            try:
                return p.chromium.launch(executable_path=exe, **opts)
            except Exception:
                pass
        try:
            return p.chromium.launch(**opts)  # bundled chromium fallback
        except Exception as bundled_error:
            raise RuntimeError(
                f"could not launch Chrome channel ({channel_error}) or bundled Chromium ({bundled_error})"
            ) from bundled_error


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene", help="path to a scene .html (or file:// / http:// URL)")
    ap.add_argument("--seconds", type=float, default=20)
    ap.add_argument("--size", default="landscape", help=f"{list(SIZES)} or WxH (default landscape)")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--bitrate", type=int, default=12_000_000, help="video bits/s for the capture")
    ap.add_argument("--params", default="", help="extra scene URL params, e.g. 'song=canon&seed=7&brand=X'")
    ap.add_argument("--out", default=str(HERE / "output"))
    ap.add_argument("--mode", choices=["av", "page"], default="av",
                    help="av: canvas+audio (default) · page: full-page DOM video, no audio")
    ap.add_argument("--headed", action="store_true", help="render on the real GPU/display (DISPLAY=:0)")
    ap.add_argument("--shot-only", action="store_true", help="no video: load, warm up, screenshot, report")
    ap.add_argument("--keep-webm", action="store_true", help="keep the raw .webm next to the .mp4")
    ap.add_argument("--name", default=None, help="output base name override (default scene-size-timestamp)")
    args = ap.parse_args()

    w, h = parse_size(args.size)
    outdir = Path(args.out); outdir.mkdir(parents=True, exist_ok=True)

    if re.match(r"^(file|https?)://", args.scene):
        url = args.scene
    else:
        scene_path = Path(args.scene).resolve()
        if not scene_path.exists():
            sys.exit(f"scene not found: {scene_path}")
        url = scene_path.as_uri()
    qs = [p for p in (args.params or "").split("&") if p]
    if not any(p.startswith("hud=") for p in qs):
        qs.append("hud=0")  # recordings default to a clean frame
    url += ("&" if "?" in url else "?") + "&".join(qs)

    name = re.sub(r"\.html?$", "", Path(args.scene.split("?")[0]).name)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = outdir / (args.name or f"{name}-{args.size}-{stamp}")

    console_errors, chunks = [], {}

    with sync_playwright() as p:
        browser = launch(p, args.headed)
        ctx_opts = dict(viewport={"width": w, "height": h}, device_scale_factor=1)
        if args.mode == "page" and not args.shot_only:
            ctx_opts.update(record_video_dir=str(outdir), record_video_size={"width": w, "height": h})
        ctx = browser.new_context(**ctx_opts)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        if args.mode == "av":
            page.add_init_script(CAPTURE_JS)
            page.expose_binding("__pushChunk", lambda _s, seq, b64: chunks.__setitem__(seq, base64.b64decode(b64)))

        print(f"▶ {url}\n  {w}x{h} @ {args.fps}fps · mode={args.mode} · {'headed' if args.headed else 'headless'}")
        page.goto(url)
        page.wait_for_function("window.__READY__ === true || !!window.__FATAL__", timeout=25_000)
        fatal = page.evaluate("window.__FATAL__ || null")
        if fatal:
            page.screenshot(path=f"{base}-FATAL.png")
            sys.exit(f"✗ scene reported fatal: {fatal}  (screenshot: {base}-FATAL.png)")

        page.evaluate("window.__start && window.__start()")

        if args.shot_only:
            page.wait_for_timeout(3000)
            shot = f"{base}.png"
            page.screenshot(path=shot)
            ctx.close(); browser.close()
            print(f"✓ screenshot {shot}")
            if console_errors:
                print("  console errors:\n   " + "\n   ".join(console_errors[:8]))
                sys.exit(1)
            print("  console clean")
            return

        ms = int(args.seconds * 1000)
        if args.mode == "av":
            ok = page.evaluate(f"window.__startCapture({args.fps}, {ms}, {args.bitrate})")
            if not ok:
                sys.exit(f"✗ capture could not start: {page.evaluate('window.__capError')}")
            page.wait_for_function("window.__capDone === true", timeout=ms + 30_000)
            err = page.evaluate("window.__capError")
            page.wait_for_timeout(500)  # let trailing chunk bindings flush
            ctx.close(); browser.close()
            if err:
                sys.exit(f"✗ MediaRecorder error: {err}")
            raw = b"".join(chunks[k] for k in sorted(chunks))
            webm = Path(f"{base}.webm"); webm.write_bytes(raw)
            print(f"  captured {len(raw)/1e6:.1f} MB ({len(chunks)} chunks)")
        else:
            page.wait_for_timeout(ms)
            ctx.close()
            vid = page.video.path() if page.video else None
            browser.close()
            if not vid:
                sys.exit("✗ playwright produced no video")
            webm = Path(f"{base}.webm"); shutil.move(vid, webm)

    if console_errors:
        print("  console errors (recording kept):\n   " + "\n   ".join(console_errors[:8]))

    ff = find_ffmpeg()
    if not ff:
        print(f"✓ {webm}  (no ffmpeg found — kept as webm)")
        return
    mp4 = f"{base}.mp4"
    r = subprocess.run(
        [ff, "-y", "-fflags", "+genpts", "-i", str(webm),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-vsync", "cfr", "-r", str(args.fps),
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", mp4],
        capture_output=True, text=True)
    if r.returncode != 0:
        print(f"✓ {webm}  (mp4 transcode failed: {r.stderr.strip().splitlines()[-1] if r.stderr else '?'} )")
        return
    if not args.keep_webm:
        webm.unlink()
    info = subprocess.run([ff, "-i", mp4, "-af", "volumedetect", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    streams = "\n   ".join(l.strip() for l in info.splitlines() if "Stream #" in l or "mean_volume" in l)
    print(f"✓ {mp4}\n   {streams}")


if __name__ == "__main__":
    main()
