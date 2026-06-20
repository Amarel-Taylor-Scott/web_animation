#!/usr/bin/env python3
"""Generate space_battle_v14_batch.json — 72 portrait review shots of
scenes/space-battle-3d.html across every scenario x camera combination."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent

SCENE = "scenes/space-battle-3d.html"
SCENARIOS = ["flak", "pdc", "torpedo", "broadside", "debris", "jump", "orbit", "ring"]
CAMS = ["orbit", "chase", "turret", "tactical", "wide"]
# the camera that frames each scenario best, for the high-intensity hero pass
HERO_CAM = {
    "flak": "turret",
    "pdc": "turret",
    "torpedo": "chase",
    "broadside": "wide",
    "debris": "orbit",
    "jump": "wide",
    "orbit": "wide",
    "ring": "orbit",
}


def main() -> None:
    shots = []
    seed = 51000

    def add(scenario: str, cam: str, round_label: str, spd: float, inten: float) -> None:
        nonlocal seed
        seed += 37
        shots.append({
            "name": f"spacebattlev14-{len(shots)+1:03d}-{scenario}-{cam}-{round_label}",
            "scene": SCENE,
            "seconds": 4.0,
            "size": "720x1280",
            "fps": 30,
            "params": (
                f"scenario={scenario}&cam={cam}&seed={seed}"
                f"&speed={spd:.2f}&intensity={inten:.2f}&autostart=1"
            ),
        })

    # round 1: full scenario x camera matrix at baseline energy (40)
    for scenario in SCENARIOS:
        for cam in CAMS:
            add(scenario, cam, "r1", 1.0, 1.0)

    # round 2: the three most dynamic cameras, hotter and reseeded (24)
    for scenario in SCENARIOS:
        for cam in ("orbit", "chase", "turret"):
            add(scenario, cam, "r2", 1.12, 1.3)

    # hero pass: best camera per scenario at maximum spectacle (8)
    for scenario in SCENARIOS:
        add(scenario, HERO_CAM[scenario], "hero", 1.2, 1.5)

    if len(shots) != 72:
        raise SystemExit(f"expected 72 shots, got {len(shots)}")
    out = HERE / "space_battle_v14_batch.json"
    out.write_text(json.dumps(shots, indent=2) + "\n")
    print(f"wrote {out} with {len(shots)} shots")


if __name__ == "__main__":
    main()
