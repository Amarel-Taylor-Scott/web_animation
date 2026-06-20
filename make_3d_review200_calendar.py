#!/usr/bin/env python3
"""Generate a 200-shot 3D/action-focused review calendar."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote


HERE = Path(__file__).resolve().parent


def add(shots, name, scene, params, seconds=4.0, size="720x1280"):
    shots.append({
        "name": f"review3d200-{len(shots)+1:03d}-{name}",
        "scene": scene,
        "seconds": seconds,
        "size": size,
        "params": params,
    })


def main() -> None:
    shots = []
    seed = 30000

    physics_scenarios = ["rigid", "marble", "domino", "fluid", "cloth", "vortex", "vehicle", "jenga", "voxel", "gravity"]
    physics_cams = ["orbit", "chase", "macro", "top"]
    for round_i in range(2):
        for scenario in physics_scenarios:
            for cam in physics_cams:
                seed += 17
                add(shots, f"physics-{scenario}-{cam}-{round_i+1}", "scenes/physics-3d-world.html",
                    f"scenario={scenario}&cam={cam}&seed={seed}&speed={1+round_i*.12:.2f}&intensity={1+round_i*.18:.2f}&autostart=1")

    weather_scenarios = ["supercell", "mammatus", "rollcloud", "microburst", "sprites", "firenado", "lenticular", "dustdevil", "hailcore", "aurora"]
    weather_cams = ["orbit", "low", "inside", "top"]
    for scenario in weather_scenarios:
        for cam in weather_cams:
            seed += 19
            add(shots, f"weather-{scenario}-{cam}", "scenes/weather-phenomena-3d.html",
                f"scenario={scenario}&cam={cam}&seed={seed}&speed=1.0&intensity=1.2&autostart=1")

    market_scenarios = ["recovery", "goldencross", "squeeze", "crash", "bear"]
    market_cams = ["orbit", "close", "top"]
    for i in range(2):
        for scenario in market_scenarios:
            for cam in market_cams:
                seed += 23
                add(shots, f"market-{scenario}-{cam}-{i+1}", "scenes/stock-market-3d.html",
                    f"scenario={scenario}&cam={cam}&seed={seed}&speed={1+i*.18:.2f}&autostart=1")

    ctas = [
        ("signup", "LuxePrompting", "LuxePrompting.com", "Get the prompts"),
        ("learn", "LuxePrompting", "LuxePrompting.com", "Learn the system"),
        ("visit", "LuxePrompting", "LuxePrompting.com", "Open the resource"),
        ("sleep", "Night Reset", "BetterSleepRoutine.com", "Start tonight"),
        ("vacation", "Dream Trip", "PlanTheEscape.com", "Book the idea"),
        ("shop", "Upgrade Pick", "SeeTheUpgrade.com", "Shop smarter"),
    ]
    for i in range(5):
        for goal, brand, url, cta in ctas:
            seed += 29
            add(shots, f"cta-{goal}-{i+1}", "scenes/action-cta-3d.html",
                f"goal={goal}&brand={quote(brand)}&url={quote(url)}&cta={quote(cta)}&seed={seed}&speed={1+i*.05:.2f}&autostart=1")

    existing = [
        ("ocean-golden-boat", "scenes/ocean.html", "mood=golden&cam=boat"),
        ("ocean-storm-boat", "scenes/ocean.html", "mood=storm&cam=boat"),
        ("stormship-storm", "scenes/storm-sea-ship.html", "mood=storm&cam=ship"),
        ("stormship-night", "scenes/storm-sea-ship.html", "mood=night&cam=low"),
        ("tempest-orbit", "scenes/tempest.html", "mode=night&cam=orbit&autostart=1"),
        ("tempest-wave", "scenes/tempest.html", "mode=night&cam=wave&autostart=1"),
        ("tempest-dawn", "scenes/tempest.html", "mode=dawn&cam=high&autostart=1"),
        ("tornado-orbit", "scenes/tornado.html", "cam=orbit"),
        ("tornado-inside", "scenes/tornado.html", "cam=inside"),
        ("volcano-wide", "scenes/volcano.html", "t0=15&cam=wide&labels=0"),
        ("volcano-ash", "scenes/volcano.html", "t0=24&cam=ash&labels=0"),
        ("solar-saturn", "scenes/solar-system.html", "cam=tour&planet=saturn&speed=1.15"),
        ("solar-jupiter", "scenes/solar-system.html", "cam=outer&planet=jupiter&speed=.9"),
        ("lorenz-orbit", "scenes/lorenz-attractor.html", "cam=orbit"),
        ("lorenz-follow", "scenes/lorenz-attractor.html", "cam=follow"),
        ("marble-follow", "scenes/marble-symphony.html", "song=canon&cam=follow"),
        ("marble-ride", "scenes/marble-symphony.html", "song=mountain&cam=ride"),
        ("underwater-school", "scenes/underwater.html", "cam=school"),
        ("underwater-wreck", "scenes/underwater.html", "cam=wreck"),
        ("raywater-storm", "scenes/raymarched-water.html", "mode=storm&quality=.65"),
    ]
    for label, scene, base_params in existing:
        seed += 31
        add(shots, f"existing-{label}", scene, f"seed={seed}&{base_params}")

    if len(shots) != 200:
        raise SystemExit(f"expected 200 shots, got {len(shots)}")
    out = HERE / "review_3d_200_batch.json"
    out.write_text(json.dumps(shots, indent=2) + "\n")
    print(f"wrote {out} with {len(shots)} shots")


if __name__ == "__main__":
    main()
