#!/usr/bin/env python3
"""Generate masters_v1.json — the standing set of 60s+ offline-rendered,
postable master clips. Rendered by batch_render_offline.py (skip-if-exists,
postable gate after each), so re-running only does missing work."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent

# name, scene, seconds, params (seed pinned per master for identical retakes)
MASTERS = [
    ("master-blackhole-edge-orbit",        "scenes/black-hole-lensing.html", 62, "mode=edge&cam=orbit&quality=1.2&seed=42"),
    ("master-blackhole-plunge-locked",     "scenes/black-hole-lensing.html", 62, "mode=plunge&cam=locked&quality=1.2&seed=42"),
    ("master-spacebattle-broadside-turret","scenes/space-battle-3d.html",    75, "scenario=broadside&cam=turret&intensity=1.3&seed=42"),
    ("master-spacebattle-flak-orbit",      "scenes/space-battle-3d.html",    75, "scenario=flak&cam=orbit&intensity=1.2&seed=42"),
    ("master-raytrace-chrome-orbit",       "scenes/raytrace-spheres.html",   62, "mode=chrome&cam=orbit&quality=1.2&seed=42"),
    ("master-raytrace-glass-macro",        "scenes/raytrace-spheres.html",   62, "mode=glass&cam=macro&quality=1.2&seed=42"),
    ("master-liquidmetal-mercury-orbit",   "scenes/liquid-metal.html",       62, "mode=mercury&cam=orbit&quality=1.2&seed=42"),
    ("master-liquidmetal-pearl-macro",     "scenes/liquid-metal.html",       62, "mode=pearl&cam=macro&quality=1.2&seed=42"),
    ("master-clouds-sunset-low",           "scenes/cloud-flythrough.html",   62, "mode=sunset&cam=low&quality=1.1&seed=42"),
    ("master-clouds-night-forward",        "scenes/cloud-flythrough.html",   62, "mode=night&cam=forward&quality=1.1&seed=42"),
    ("master-marble-canon-follow",         "scenes/marble-symphony.html",    62, "song=canon&cam=follow&seed=7"),
    ("master-ocean-storm-boat",            "scenes/ocean.html",              62, "mood=storm&cam=boat&seed=11"),
    ("master-tornado-inside",              "scenes/tornado.html",            62, "cam=inside&seed=23"),
    ("master-tempest-night-wave",          "scenes/tempest.html",            62, "mode=night&cam=wave&seed=31"),
    ("master-solar-saturn-tour",           "scenes/solar-system.html",       62, "cam=tour&planet=saturn&speed=1.1&seed=5"),
]


def main() -> None:
    shots = [{
        "name": name,
        "scene": scene,
        "seconds": float(seconds),
        "fps": 30,
        "size": "720x1280",
        "params": f"{params}&autostart=1",
    } for name, scene, seconds, params in MASTERS]
    out = HERE / "masters_v1.json"
    out.write_text(json.dumps(shots, indent=2) + "\n")
    print(f"wrote {out} with {len(shots)} masters")


if __name__ == "__main__":
    main()
