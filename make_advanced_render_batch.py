#!/usr/bin/env python3
"""Generate advanced_render_v1_batch.json — 80 portrait review shots across the
four advanced-rendering shader engines (raytracer, liquid metal, black hole,
volumetric clouds): full mode x camera matrix per scene."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent

SCENES = [
    ("rt", "scenes/raytrace-spheres.html",
     ["chrome", "glass", "gold", "neon", "mix"],
     ["orbit", "low", "macro", "top"]),
    ("lm", "scenes/liquid-metal.html",
     ["mercury", "gold", "copper", "obsidian", "pearl"],
     ["orbit", "macro", "top", "front"]),
    ("bh", "scenes/black-hole-lensing.html",
     ["disk", "edge", "top", "plunge", "lens"],
     ["orbit", "locked", "tilt", "drift"]),
    ("cl", "scenes/cloud-flythrough.html",
     ["sunset", "dawn", "storm", "night", "canyon"],
     ["forward", "low", "high", "bank"]),
]


def main() -> None:
    shots = []
    seed = 61000

    for key, scene, modes, cams in SCENES:
        for m in modes:
            for cam in cams:
                seed += 41
                shots.append({
                    "name": f"advrender1-{len(shots)+1:03d}-{key}-{m}-{cam}",
                    "scene": scene,
                    "seconds": 4.0,
                    "size": "720x1280",
                    "fps": 30,
                    "params": f"mode={m}&cam={cam}&seed={seed}&speed=1.00&autostart=1",
                })

    if len(shots) != 80:
        raise SystemExit(f"expected 80 shots, got {len(shots)}")
    out = HERE / "advanced_render_v1_batch.json"
    out.write_text(json.dumps(shots, indent=2) + "\n")
    print(f"wrote {out} with {len(shots)} shots")


if __name__ == "__main__":
    main()
