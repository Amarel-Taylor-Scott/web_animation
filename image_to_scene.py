#!/usr/bin/env python3
"""image_to_scene.py — image → 3D mesh → GLB → recordable turntable scene.

The MVP rung of the image→Three.js engine ladder (see the ChatGPT-spec'd
architecture: preprocess → depth → mesh → GLB → viewer). This implementation
is CPU-only and self-contained: a luminance+dome heuristic depth produces an
"inflated relief" mesh textured with the source image, exported as GLB via
trimesh, then embedded base64 into scenes/_object3d_template.html so the
result runs on file:// with zero fetches and records through the normal
harness (record_scene.py / render_scene_offline.py).

Also accepts an existing .glb directly (--glb), which turns any model —
e.g. the CC0 Kenney kit vehicles in assets/kenney-racing/ — into a postable
studio-turntable scene in one command.

Usage:
  PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
  $PY image_to_scene.py photo.png --name my-object --mask auto
  $PY image_to_scene.py --glb assets/kenney-racing/vehicle-truck-green.glb \
      --name kenney-truck --title "RACE TRUCK" --subtitle "CC0 · Kenney starter kit"

Upgrade path (documented, not built): swap depth_heuristic() for a MiDaS /
Depth-Anything transformers backend, or replace the whole mesh stage with a
single-image-to-3D model (TripoSR-class) — the GLB handoff stays identical.
"""
import argparse, base64, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

REPO = Path(__file__).resolve().parent
TEMPLATE = REPO / "scenes" / "_object3d_template.html"


def load_mask(img: Image.Image, mode: str) -> np.ndarray:
    w, h = img.size
    if mode == "alpha" and "A" in img.getbands():
        m = np.asarray(img.getchannel("A"), dtype=np.float32) / 255.0
    elif mode == "auto":
        rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
        corners = np.stack([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]])
        bg = corners.mean(axis=0)
        dist = np.linalg.norm(rgb - bg, axis=2)
        m = np.clip((dist - 28.0) / 40.0, 0.0, 1.0)
    else:  # none → full-frame relief card
        m = np.ones((h, w), dtype=np.float32)
    mim = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(2, min(w, h) // 160)))
    return np.asarray(mim, dtype=np.float32) / 255.0


def depth_heuristic(img: Image.Image, mask: np.ndarray) -> np.ndarray:
    """0..1 depth: brighter = nearer, plus a centroid dome, feathered by mask."""
    w, h = img.size
    lum = np.asarray(img.convert("L"), dtype=np.float32) / 255.0
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    tot = mask.sum() + 1e-6
    cx, cy = (xs * mask).sum() / tot, (ys * mask).sum() / tot
    r = np.sqrt(((xs - cx) / (w * 0.5)) ** 2 + ((ys - cy) / (h * 0.5)) ** 2)
    dome = np.clip(1.0 - r, 0.0, 1.0) ** 0.8
    d = (0.45 * lum + 0.55 * dome) * mask
    dim = Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(2, min(w, h) // 90)))
    d = np.asarray(dim, dtype=np.float32) / 255.0
    if d.max() > 1e-6:
        d = d / d.max()
    return d * mask


def relief_glb(img_path: Path, mask_mode: str, grid: int, depth_scale: float) -> bytes:
    import trimesh

    img = Image.open(img_path)
    img = img.convert("RGBA") if "A" in img.getbands() else img.convert("RGB")
    mask = load_mask(img, mask_mode)
    depth = depth_heuristic(img, mask)
    w, h = img.size
    gw = grid if w >= h else max(8, int(grid * w / h))
    gh = grid if h > w else max(8, int(grid * h / w))
    sx = np.linspace(0, w - 1, gw).astype(int)
    sy = np.linspace(0, h - 1, gh).astype(int)
    D = depth[np.ix_(sy, sx)]
    M = mask[np.ix_(sy, sx)]

    world = 1.7
    W = world if w >= h else world * w / h
    H = world if h > w else world * h / w
    xs = (np.linspace(0, 1, gw) - 0.5) * W
    ys = (0.5 - np.linspace(0, 1, gh)) * H
    X, Y = np.meshgrid(xs, ys)
    Zf = D * depth_scale            # front (toward viewer)
    Zb = -D * depth_scale * 0.55    # back (inflated)

    n = gw * gh
    vf = np.stack([X, Y, Zf], axis=-1).reshape(-1, 3)
    vb = np.stack([X, Y, Zb], axis=-1).reshape(-1, 3)
    verts = np.concatenate([vf, vb])
    u = np.repeat(np.linspace(0, 1, gw)[None, :], gh, 0)
    v = np.repeat((1 - np.linspace(0, 1, gh))[:, None], gw, 1)
    uv = np.stack([u, v], axis=-1).reshape(-1, 2)
    uvs = np.concatenate([uv, uv])

    faces = []
    keep = M > 0.02
    for r in range(gh - 1):
        for c in range(gw - 1):
            if mask_mode != "none" and not (keep[r, c] or keep[r + 1, c] or keep[r, c + 1] or keep[r + 1, c + 1]):
                continue
            a = r * gw + c; b = a + 1; cc = a + gw; d2 = cc + 1
            faces.append([a, cc, b]); faces.append([b, cc, d2])           # front
            A, B, C, D2 = a + n, b + n, cc + n, d2 + n                    # back (reversed)
            faces.append([A, B, C]); faces.append([B, D2, C])
    mesh = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=uvs, image=img.convert("RGB"))
    scene = trimesh.Scene([mesh])
    return scene.export(file_type="glb")


def emit_scene(glb: bytes, name: str, title: str, subtitle: str) -> Path:
    tpl = TEMPLATE.read_text()
    out = (tpl.replace("__TITLE_TEXT__", title)
              .replace("__SUBTITLE__", subtitle)
              .replace("__GLB_B64__", base64.b64encode(glb).decode("ascii")))
    path = REPO / "scenes" / f"obj-{name}.html"
    path.write_text(out)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", nargs="?", help="source image (png/jpg)")
    ap.add_argument("--glb", help="skip generation, embed this existing .glb")
    ap.add_argument("--name", required=True, help="scene name → scenes/obj-<name>.html")
    ap.add_argument("--title", default=None)
    ap.add_argument("--subtitle", default="generated object · studio turntable")
    ap.add_argument("--mask", choices=["alpha", "auto", "none"], default="auto")
    ap.add_argument("--grid", type=int, default=150)
    ap.add_argument("--depth-scale", type=float, default=0.34)
    ap.add_argument("--save-glb", help="also write the GLB to this path")
    a = ap.parse_args()

    if not a.glb and not a.image:
        ap.error("give an image or --glb")
    if a.glb:
        src = a.glb
        try:
            # round-trip through trimesh: resolves relative texture URIs
            # (e.g. Kenney's Textures/colormap.png) and re-embeds them so the
            # emitted scene needs no fetches on file://
            import trimesh
            glb = trimesh.load(a.glb, force="scene").export(file_type="glb")
        except Exception as e:
            print(f"  (repack failed: {e}; embedding raw bytes)")
            glb = Path(a.glb).read_bytes()
    else:
        glb = relief_glb(Path(a.image), a.mask, a.grid, a.depth_scale)
        src = a.image
    if a.save_glb:
        Path(a.save_glb).write_bytes(glb)
    title = a.title or a.name.replace("-", " ").upper()
    path = emit_scene(glb, a.name, title, a.subtitle)
    kb = len(glb) // 1024
    print(f"✓ {path.relative_to(REPO)}  (embedded GLB {kb} KB, from {src})")
    print(f"  smoke:  record_scene.py scenes/obj-{a.name}.html --shot-only")
    print(f"  master: render_scene_offline.py scenes/obj-{a.name}.html --seconds 30 "
          f"--fps 30 --size 720x1280 --params \"autostart=1&seed=2\"")


if __name__ == "__main__":
    main()
