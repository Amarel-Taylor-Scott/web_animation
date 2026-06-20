#!/usr/bin/env python3
"""Compose a finished clip from a rendered MP4: burned-in hook caption at the
top for the first seconds, optional darkened CTA end card at the tail.

The ClipForge/ShortGPT-shaped step from CONTENT_FACTORY_ARCHITECTURE.md.
Text layers are rendered to transparent PNGs with PIL and applied with
ffmpeg's core `overlay` filter (no drawtext on this host's ffmpeg builds).
Video-only compositing; the scene's own audio passes through untouched.

  PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python   # has PIL
  $PY compose_clip.py output/master-blackhole-edge-orbit.mp4 \
      --hook "This is what gravity does to light" \
      --cta "Follow for more real-time renders" --end-card 3

  $PY compose_clip.py output/spacebattlev14-001-flak-orbit-r1.mp4 --from-sheet --end-card 2
      # hook/CTA pulled from output/social_review_sheet.json by file name

Brand text stays an explicit opt-in (--brand) and renders LARGE in-media,
never in captions — per the brand policy.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from glob import glob
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("✗ needs PIL — run with image_gen_v1's venv python")

HERE = Path(__file__).resolve().parent
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def find_ffmpeg() -> str:
    hits = sorted(glob(str(Path.home() / ".cache/ms-playwright/ffmpeg-*/ffmpeg-linux")))
    if hits:
        return hits[-1]
    from shutil import which
    ff = which("ffmpeg") or str(Path.home() / ".local/share/aidr-tools/ffmpeg")
    if not Path(ff).exists():
        sys.exit("✗ no ffmpeg found")
    return ff


def probe_size_duration(ff: str, path: Path) -> tuple[int, int, float]:
    info = subprocess.run([ff, "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"(\d{3,4})x(\d{3,4})", info)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    if not m or not d:
        sys.exit(f"✗ could not probe {path}")
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    return int(m.group(1)), int(m.group(2)), dur


def wrap_to_width(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and draw.textlength(trial, font=font) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def text_block(width: int, text: str, font_path: str, fontsize: int,
               fill=(255, 255, 255, 255), stroke=(0, 0, 0, 220)) -> Image.Image:
    """Transparent PNG of centered, wrapped, stroked text sized to content.

    Auto-shrinks the font until the widest wrapped line fits the safe width, so
    long captions OR unbreakable long words (e.g. a brand) can never overflow.
    """
    max_w = int(width * .88)
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    font = ImageFont.truetype(font_path, fontsize)
    lines = wrap_to_width(probe, text, font, max_w)
    while fontsize > 14 and max((probe.textlength(ln, font=font) for ln in lines), default=0) > max_w:
        fontsize = int(fontsize * 0.92)
        font = ImageFont.truetype(font_path, fontsize)
        lines = wrap_to_width(probe, text, font, max_w)
    lh = int(fontsize * 1.24)
    sw = max(2, fontsize // 13)
    img = Image.new("RGBA", (width, lh * len(lines) + sw * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        x = (width - d.textlength(line, font=font)) / 2
        d.text((x, sw * 2 + i * lh), line, font=font, fill=fill,
               stroke_width=sw, stroke_fill=stroke)
    return img


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4", help="rendered clip to compose")
    ap.add_argument("--hook", default=None, help="caption text shown at the top")
    ap.add_argument("--hook-seconds", type=float, default=4.0)
    ap.add_argument("--cta", default=None, help="end-card call to action")
    ap.add_argument("--end-card", type=float, default=0.0, help="seconds of darkened CTA card at the tail (0 = off)")
    ap.add_argument("--brand", default=None, help="LARGE in-media brand text on the end card (policy: never in captions)")
    ap.add_argument("--from-sheet", action="store_true", help="pull hook/cta from output/social_review_sheet.json")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    src = Path(args.mp4)
    if not src.exists():
        sys.exit(f"✗ not found: {src}")
    ff = find_ffmpeg()
    w, h, dur = probe_size_duration(ff, src)

    hook, cta = args.hook, args.cta
    if args.from_sheet:
        sheet = HERE / "output" / "social_review_sheet.json"
        if sheet.exists():
            rows = {r["name"]: r for r in json.loads(sheet.read_text())}
            row = rows.get(src.stem)
            if row:
                hook = hook or row["hook"]
                cta = cta or row["cta"]
            else:
                print(f"  (no sheet row named {src.stem} — using flags only)")
    if not hook and not args.end_card:
        sys.exit("✗ nothing to compose: pass --hook and/or --end-card (with --cta)")

    tmpdir = Path(tempfile.mkdtemp(prefix="compose-"))
    inputs, chains = [str(src)], []
    layer = "[0:v]"
    idx = 1

    if hook:
        hook_png = tmpdir / "hook.png"
        text_block(w, hook, FONT_BOLD, max(28, int(w * .062))).save(hook_png)
        inputs.append(str(hook_png))
        he = args.hook_seconds
        if args.end_card > 0:                      # never let the hook bleed onto the end card
            he = min(he, max(0.5, dur - args.end_card))
        chains.append(f"{layer}[{idx}:v]overlay=0:{int(h*.075)}:enable='lt(t,{he:.2f})'[v{idx}]")
        layer = f"[v{idx}]"
        idx += 1

    if args.end_card > 0:
        start = max(0.0, dur - args.end_card)
        card = Image.new("RGBA", (w, h), (0, 0, 0, 158))
        cy = int(h * .42)
        if cta:
            block = text_block(w, cta, FONT_BOLD, max(30, int(w * .072)))
            card.alpha_composite(block, (0, cy - block.height // 2))
            cy += block.height // 2 + int(h * .035)
        if args.brand:
            block = text_block(w, args.brand, FONT_SERIF, max(40, int(w * .1)),
                               fill=(255, 210, 138, 255), stroke=(20, 12, 0, 200))
            card.alpha_composite(block, (0, cy))
        card_png = tmpdir / "card.png"
        card.save(card_png)
        inputs.append(str(card_png))
        chains.append(f"{layer}[{idx}:v]overlay=0:0:enable='gte(t,{start:.2f})'[v{idx}]")
        layer = f"[v{idx}]"
        idx += 1

    outdir = HERE / "output" / "composed"
    outdir.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else outdir / f"{src.stem}-final.mp4"
    cmd = [ff, "-y"]
    for i in inputs:
        cmd += ["-i", i]
    cmd += ["-filter_complex", ";".join(chains), "-map", layer, "-map", "0:a?",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    for f in tmpdir.iterdir():
        f.unlink()
    tmpdir.rmdir()
    if r.returncode != 0:
        sys.exit(f"✗ ffmpeg failed: {r.stderr.strip().splitlines()[-1] if r.stderr else '?'}")
    print(f"✓ {out}")


if __name__ == "__main__":
    main()
