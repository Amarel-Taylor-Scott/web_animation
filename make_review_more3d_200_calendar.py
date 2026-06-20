#!/usr/bin/env python3
"""Generate a second 200-shot 3D/action review calendar.

This batch intentionally avoids the review3d200-* filename prefix so it can
sit beside the first 200 clips without collisions.
"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote


HERE = Path(__file__).resolve().parent


def add(shots, name, scene, params, seconds=4.0, size="720x1280"):
    shots.append({
        "name": f"reviewmore3d-{len(shots)+1:03d}-{name}",
        "scene": scene,
        "seconds": seconds,
        "size": size,
        "params": params,
    })


def main() -> None:
    shots = []
    seed = 50000

    # More advanced 3D physics, with new seeds and faster intensities.
    physics_scenarios = [
        "rigid", "marble", "domino", "fluid", "cloth",
        "vortex", "vehicle", "jenga", "voxel", "gravity",
    ]
    physics_cams = ["orbit", "chase", "macro", "top"]
    for round_i in range(2):
        for scenario in physics_scenarios:
            for cam in physics_cams:
                seed += 37
                add(
                    shots,
                    f"physics2-{scenario}-{cam}-{round_i+1}",
                    "scenes/physics-3d-world.html",
                    (
                        f"scenario={scenario}&cam={cam}&seed={seed}"
                        f"&speed={1.18 + round_i * .16:.2f}"
                        f"&intensity={1.18 + round_i * .22:.2f}&autostart=1"
                    ),
                )

    # Weather variants tuned for high-energy social clips.
    weather_scenarios = [
        "supercell", "mammatus", "rollcloud", "microburst", "sprites",
        "firenado", "lenticular", "dustdevil", "hailcore", "aurora",
    ]
    weather_cams = ["orbit", "low", "inside", "top"]
    for scenario in weather_scenarios:
        for cam in weather_cams:
            seed += 41
            add(
                shots,
                f"weather2-{scenario}-{cam}",
                "scenes/weather-phenomena-3d.html",
                f"scenario={scenario}&cam={cam}&seed={seed}&speed=1.22&intensity=1.55&autostart=1",
            )

    # More market indicator clips, still synthetic-only.
    market_scenarios = ["recovery", "goldencross", "squeeze", "crash", "bear"]
    market_cams = ["orbit", "close", "top"]
    for i in range(2):
        for scenario in market_scenarios:
            for cam in market_cams:
                seed += 43
                add(
                    shots,
                    f"market2-{scenario}-{cam}-{i+1}",
                    "scenes/stock-market-3d.html",
                    f"scenario={scenario}&cam={cam}&seed={seed}&speed={1.28 + i * .14:.2f}&autostart=1",
                )

    # Direct-response/action visuals. These are intended to be reviewed as
    # templates; swap the URL/copy per campaign.
    ctas = [
        ("signup", "LuxePrompting", "LuxePrompting.com", "Get the prompts"),
        ("learn", "LuxePrompting", "LuxePrompting.com", "Learn the system"),
        ("visit", "LuxePrompting", "LuxePrompting.com", "Open the resource"),
        ("sleep", "Night Reset", "BetterSleepRoutine.com", "Start tonight"),
        ("vacation", "Dream Trip", "PlanTheEscape.com", "Book the idea"),
        ("shop", "Upgrade Pick", "SeeTheUpgrade.com", "Shop smarter"),
    ]
    for i in range(3):
        for goal, brand, url, cta in ctas:
            seed += 47
            add(
                shots,
                f"cta2-{goal}-{i+1}",
                "scenes/action-cta-3d.html",
                (
                    f"goal={goal}&brand={quote(brand)}&url={quote(url)}"
                    f"&cta={quote(cta)}&seed={seed}&speed={1.18 + i * .07:.2f}&autostart=1"
                ),
            )

    # Broader catalog scenes that were not emphasized in the first 200. Keep
    # parameters conservative: most of these scenes ignore unknown URL params.
    catalog = [
        ("avalanche-crest", "scenes/avalanche.html", "mode=slab&cam=wide"),
        ("bike-lean-apex", "scenes/bike-lean-physics.html", "mode=apex&cam=follow"),
        ("bridge-flutter", "scenes/bridge-resonance.html", "mode=flutter&cam=wide"),
        ("dam-breach-wave", "scenes/dam-breach-flood.html", "mode=breach&cam=side"),
        ("earthquake-fault", "scenes/earthquake-fault.html", "mode=rupture&cam=cutaway"),
        ("ecosystem-agents", "scenes/ecosystem-agents.html", "mode=predator&cam=wide"),
        ("fabric-tear", "scenes/fabric-simulation.html", "mode=tear&cam=close"),
        ("ferrofluid-spikes", "scenes/ferrofluid-spikes.html", "mode=macro&cam=close"),
        ("halo-energy-ring", "scenes/halo-energy-ring.html", "mode=pulse&cam=orbit"),
        ("helicopter-downwash", "scenes/helicopter-downwash.html", "mode=slalom&cam=chase"),
        ("hurricane-eye", "scenes/hurricane-eye.html", "mode=eye&cam=inside"),
        ("hydroelectric-dam", "scenes/hydroelectric-dam.html", "mode=cutaway&cam=wide"),
        ("jet-engine-cutaway", "scenes/jet-engine-cutaway.html", "mode=afterburner&cam=close"),
        ("lightning-leader", "scenes/lightning-leader.html", "mode=leader&cam=wide"),
        ("market-economy-flow", "scenes/market-economy-flow.html", "mode=network&cam=orbit"),
        ("metal-fatigue-crack", "scenes/metal-fatigue-crack.html", "mode=macro&cam=close"),
        ("mine-tunnel-cutaway", "scenes/mine-tunnel-cutaway.html", "mode=borer&cam=cutaway"),
        ("pendulum-wave", "scenes/pendulum-wave.html", "mode=phase&cam=wide"),
        ("predator-valley", "scenes/predator-valley.html", "mode=chase&cam=wide"),
        ("rain-window", "scenes/rain-window.html", "mode=race&cam=macro"),
        ("reaction-diffusion", "scenes/reaction-diffusion.html", "mode=turing&cam=macro"),
        ("rock-crusher", "scenes/rock-crusher-mechanism.html", "mode=crush&cam=cutaway"),
        ("rocket-plumbing", "scenes/rocket-engine-plumbing.html", "mode=ignition&cam=cutaway"),
        ("seed-canopy", "scenes/seed-to-canopy.html", "mode=timelapse&cam=wide"),
        ("smoke-fire", "scenes/smoke-fire-field.html", "mode=plume&cam=wide"),
        ("solar-flare", "scenes/solar-flare.html", "mode=cme&cam=orbit"),
        ("star-warp", "scenes/star-warp-tunnel.html", "mode=warp&cam=tunnel"),
        ("tactical-map", "scenes/tactical-strategy-map.html", "mode=arrows&cam=top"),
        ("terrarium", "scenes/terrarium-world.html", "mode=rain&cam=orbit"),
        ("tiny-planet", "scenes/tiny-planet.html", "mode=orbit&cam=wide"),
        ("tower-construction", "scenes/tower-construction.html", "mode=crane&cam=wide"),
        ("traffic-flow", "scenes/traffic-flow.html", "mode=jam&cam=top"),
        ("vertex-morph", "scenes/vertex-polygon-morph.html", "mode=evolve&cam=orbit"),
        ("watershed", "scenes/watershed.html", "mode=rain&cam=top"),
        ("wildfire-front", "scenes/wildfire-front.html", "mode=ember&cam=wide"),
        ("oasis", "scenes/oasis.html", "mode=night&cam=wide"),
        ("marble-alt", "scenes/marble-symphony.html", "song=toccata&cam=ride"),
        ("underwater-alt", "scenes/underwater.html", "cam=reef"),
        ("ocean-moon", "scenes/ocean.html", "mood=moonlight&cam=boat"),
        ("raywater-sunset", "scenes/raymarched-water.html", "mode=sunset&quality=.65"),
    ]
    for label, scene, base_params in catalog[:20]:
        seed += 53
        add(shots, f"catalog-{label}", scene, f"seed={seed}&{base_params}&autostart=1")

    # Another 32 shader/3D world shots to round the batch to 200.
    showcases = [
        ("tempest-inside", "scenes/tempest.html", "mode=night&cam=wave&autostart=1"),
        ("tempest-high", "scenes/tempest.html", "mode=dawn&cam=high&autostart=1"),
        ("tornado-ef5", "scenes/tornado.html", "preset=ef5&cam=inside"),
        ("tornado-fire", "scenes/tornado.html", "preset=firenado&cam=orbit"),
        ("volcano-blue", "scenes/volcano.html", "preset=bluelava&t0=20&cam=wide&labels=0"),
        ("volcano-pyro", "scenes/volcano.html", "preset=pyroclastic&t0=28&cam=ash&labels=0"),
        ("solar-mars", "scenes/solar-system.html", "cam=tour&planet=mars&speed=1.2"),
        ("solar-neptune", "scenes/solar-system.html", "cam=outer&planet=neptune&speed=.95"),
        ("lorenz-wide", "scenes/lorenz-attractor.html", "cam=orbit"),
        ("lorenz-macro", "scenes/lorenz-attractor.html", "cam=follow"),
        ("stormship-low", "scenes/storm-sea-ship.html", "mood=storm&cam=low"),
        ("stormship-ship", "scenes/storm-sea-ship.html", "mood=night&cam=ship"),
        ("stock-squeeze", "scenes/stock-market-3d.html", "scenario=squeeze&cam=close&speed=1.35&autostart=1"),
        ("stock-cross", "scenes/stock-market-3d.html", "scenario=goldencross&cam=orbit&speed=1.35&autostart=1"),
        ("weather-supercell", "scenes/weather-phenomena-3d.html", "scenario=supercell&cam=inside&intensity=1.7&autostart=1"),
        ("weather-microburst", "scenes/weather-phenomena-3d.html", "scenario=microburst&cam=low&intensity=1.7&autostart=1"),
        ("physics-jenga", "scenes/physics-3d-world.html", "scenario=jenga&cam=macro&speed=1.4&intensity=1.5&autostart=1"),
        ("physics-vehicle", "scenes/physics-3d-world.html", "scenario=vehicle&cam=chase&speed=1.4&intensity=1.5&autostart=1"),
        ("physics-fluid", "scenes/physics-3d-world.html", "scenario=fluid&cam=macro&speed=1.4&intensity=1.5&autostart=1"),
        ("physics-gravity", "scenes/physics-3d-world.html", "scenario=gravity&cam=top&speed=1.4&intensity=1.5&autostart=1"),
        ("cta-signup-fast", "scenes/action-cta-3d.html", "goal=signup&brand=LuxePrompting&url=LuxePrompting.com&cta=Get%20the%20prompts&speed=1.35&autostart=1"),
        ("cta-learn-fast", "scenes/action-cta-3d.html", "goal=learn&brand=LuxePrompting&url=LuxePrompting.com&cta=Learn%20the%20system&speed=1.35&autostart=1"),
        ("cta-visit-fast", "scenes/action-cta-3d.html", "goal=visit&brand=LuxePrompting&url=LuxePrompting.com&cta=Open%20the%20resource&speed=1.35&autostart=1"),
        ("ocean-storm-alt", "scenes/ocean.html", "mood=storm&cam=boat"),
        ("ocean-golden-alt", "scenes/ocean.html", "mood=golden&cam=boat"),
        ("underwater-wreck-alt", "scenes/underwater.html", "cam=wreck"),
        ("underwater-school-alt", "scenes/underwater.html", "cam=school"),
        ("raywater-noon", "scenes/raymarched-water.html", "mode=noon&quality=.65"),
        ("raywater-moon", "scenes/raymarched-water.html", "mode=moonlight&quality=.65"),
        ("marble-canon-wide", "scenes/marble-symphony.html", "song=canon&cam=wide"),
        ("marble-mountain-ride", "scenes/marble-symphony.html", "song=mountain&cam=ride"),
        ("marble-toccata-follow", "scenes/marble-symphony.html", "song=toccata&cam=follow"),
    ]
    for label, scene, base_params in showcases[:12]:
        seed += 59
        add(shots, f"showcase-{label}", scene, f"seed={seed}&{base_params}")

    if len(shots) != 200:
        raise SystemExit(f"expected 200 shots, got {len(shots)}")
    out = HERE / "review_more3d_200_batch.json"
    out.write_text(json.dumps(shots, indent=2) + "\n")
    print(f"wrote {out} with {len(shots)} shots")


if __name__ == "__main__":
    main()
