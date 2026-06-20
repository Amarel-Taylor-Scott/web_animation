#!/usr/bin/env python3
"""Generate a 200-shot review calendar from the current scene library."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent

VARIANTS = {
    "avalanche.html": ["view=wide&snow=1.15&steep=.95", "view=follow&snow=1.4&steep=1.2", "view=top&snow=.9&steep=.8"],
    "bike-lean-physics.html": ["mode=apex&grip=1&speed=1", "mode=fast&grip=.9&speed=1.25", "mode=rain&grip=.55&speed=1.1"],
    "bridge-resonance.html": ["mode=flutter&wind=1.0", "mode=resonance&wind=1.35", "mode=damped&wind=1.1"],
    "dam-breach-flood.html": ["mode=crack&water=1.0&slope=1.0", "mode=breach&water=1.35&slope=1.1", "mode=overtop&water=1.2&slope=.8"],
    "earthquake-fault.html": ["view=cutaway&mag=6.6&stress=.9", "view=city&mag=7.4&stress=1.25", "view=map&mag=8.0&stress=1.5"],
    "ecosystem-agents.html": ["mode=balance&agents=1&food=1", "mode=boom&agents=1.25&food=1.5", "mode=collapse&agents=1.15&food=.55"],
    "fabric-simulation.html": ["style=silk&wind=1.2&gravity=1", "style=flag&wind=1.8&gravity=1", "style=tear&wind=1.5&gravity=1.15"],
    "ferrofluid-spikes.html": ["mode=macro&strength=1.0&spikes=1", "mode=field&strength=1.45&spikes=1.3", "mode=storm&strength=1.7&spikes=1.6"],
    "halo-energy-ring.html": ["mode=calm&color=cyan", "mode=pulse&color=gold", "mode=overload&color=magenta"],
    "helicopter-downwash.html": ["mode=hover&rpm=1.0", "mode=dust&rpm=1.35", "mode=rescue&rpm=1.15"],
    "hurricane-eye.html": ["mode=eye&intensity=.95", "mode=wall&intensity=1.3", "mode=stormsurge&intensity=1.45"],
    "hydroelectric-dam.html": ["mode=power&gate=1&head=1", "mode=spillway&gate=1.4&head=1.2", "mode=drought&gate=.55&head=.75"],
    "jet-engine-cutaway.html": ["mode=idle&throttle=.35", "mode=takeoff&throttle=1.0", "mode=afterburn&throttle=1.25"],
    "lightning-leader.html": ["mode=single&speed=1&rods=1", "mode=fork&speed=1.25&rods=1.5", "mode=storm&speed=1.5&rods=2"],
    "lorenz-attractor.html": ["cam=orbit", "cam=follow", "cam=macro"],
    "marble-symphony.html": ["song=ode&cam=wide", "song=canon&cam=follow", "song=mountain&cam=ride"],
    "market-economy-flow.html": ["mode=equilibrium&supply=1&demand=1", "mode=shortage&supply=.65&demand=1.35", "mode=boom&supply=1.15&demand=1.5"],
    "metal-fatigue-crack.html": ["mode=beam&load=1&cycles=1", "mode=bolt&load=1.35&cycles=1.25", "mode=turbine&load=1.55&cycles=1.5"],
    "mine-tunnel-cutaway.html": ["mode=ore&depth=1&drill=1", "mode=ventilation&depth=1.2&drill=1.1", "mode=stress&depth=1.45&drill=1.2"],
    "oasis.html": ["t0=5&labels=0", "t0=11&labels=0", "t0=17&labels=0"],
    "ocean.html": ["mood=golden&cam=boat", "mood=storm&cam=boat", "mood=moon&cam=wide"],
    "pendulum-wave.html": ["mode=wave&count=24&energy=1", "mode=canon&count=32&energy=1.1", "mode=chaos&count=40&energy=1.2"],
    "predator-valley.html": ["t0=3&labels=0", "t0=10&labels=0", "t0=18&labels=0"],
    "rain-window.html": ["palette=neon&density=1.15&cars=1", "palette=amber&density=1.35&cars=1", "palette=blue&density=.95&cars=0"],
    "raymarched-water.html": ["mode=sunset&quality=.6", "mode=storm&quality=.55", "mode=moon&quality=.6"],
    "reaction-diffusion.html": ["palette=neon&feed=.038&kill=.061", "palette=mono&feed=.026&kill=.055", "palette=heat&feed=.05&kill=.063"],
    "rock-crusher-mechanism.html": ["mode=jaw&feed=1&speed=1", "mode=hammer&feed=1.35&speed=1.2", "mode=conveyor&feed=1.15&speed=1.4"],
    "rocket-engine-plumbing.html": ["mode=startup&throttle=.55", "mode=takeoff&throttle=1", "mode=chilldown&throttle=.75"],
    "seed-to-canopy.html": ["t0=6&labels=0", "t0=18&labels=0", "t0=32&labels=0"],
    "smoke-fire-field.html": ["mode=smoke&density=1.1&turbulence=1", "mode=fire&density=1.25&turbulence=1.25", "mode=ember&density=1&turbulence=1.55"],
    "solar-flare.html": ["mode=calm&intensity=.8", "mode=flare&intensity=1.3", "mode=storm&intensity=1.6"],
    "solar-system.html": ["cam=tour&planet=saturn&speed=1", "cam=inner&planet=mars&speed=1.25", "cam=outer&planet=jupiter&speed=.9"],
    "star-warp-tunnel.html": ["mode=calm&speed=1&stars=1", "mode=warp&speed=1.6&stars=1.3", "mode=hyperspace&speed=2.1&stars=1.6"],
    "storm-sea-ship.html": ["mood=storm&cam=ship", "mood=dawn&cam=wide", "mood=night&cam=low"],
    "tactical-strategy-map.html": ["mode=flank&units=1&tempo=1", "mode=supply&units=1.15&tempo=1.2", "mode=encircle&units=1.25&tempo=1.35"],
    "tempest.html": ["mode=night&cam=orbit&autostart=1", "mode=night&cam=wave&autostart=1", "mode=dawn&cam=high&autostart=1"],
    "terrarium-world.html": ["t0=8&speed=1&labels=0", "t0=22&speed=1.2&labels=0", "t0=40&speed=1.35&labels=0"],
    "tiny-planet.html": ["t0=4&speed=1.1&labels=0", "t0=12&speed=1.25&labels=0", "t0=22&speed=1.4&labels=0"],
    "today-in-history.html": ["date=1969-07-20&t0=5", "date=1903-12-17&t0=8", "date=1977-09-05&t0=12"],
    "tornado.html": ["cam=orbit", "cam=inside", "cam=close"],
    "tower-construction.html": ["mode=steel&floors=1&speed=1", "mode=night&floors=1.3&speed=1.25", "mode=megatower&floors=1.6&speed=1.4"],
    "traffic-flow.html": ["view=road&density=.9", "view=jam&density=1.35", "view=map&density=1.1"],
    "underwater.html": ["cam=reef", "cam=school", "cam=wreck"],
    "vertex-polygon-morph.html": ["mode=orbit&shape=icosa&detail=1", "mode=explode&shape=torus&detail=1.3", "mode=crystal&shape=star&detail=1.5"],
    "volcano.html": ["t0=6&cam=wide&labels=0", "t0=15&cam=close&labels=0", "t0=24&cam=ash&labels=0"],
    "watershed.html": ["t0=4&labels=0", "t0=10&labels=0", "t0=18&labels=0"],
    "wildfire-front.html": ["view=wide&wind=.8&dry=1", "view=front&wind=1.3&dry=1.25", "view=overhead&wind=1.1&dry=1.5"],
}


def main() -> None:
    scenes = sorted(p.name for p in (HERE / "scenes").glob("*.html") if p.name != "_template.html")
    missing = [s for s in scenes if s not in VARIANTS]
    if missing:
        raise SystemExit(f"missing variant definitions: {missing}")

    shots = []
    i = 0
    while len(shots) < 200:
        scene = scenes[i % len(scenes)]
        variants = VARIANTS[scene]
        variant = variants[(i // len(scenes)) % len(variants)]
        seed = 9000 + i * 17
        params = f"seed={seed}&{variant}"
        shots.append({
            "name": f"review200-{len(shots)+1:03d}-{scene[:-5].replace('_','-')}",
            "scene": f"scenes/{scene}",
            "seconds": 4.0,
            "size": "720x1280",
            "params": params,
        })
        i += 1

    out = HERE / "review_200_batch.json"
    out.write_text(json.dumps(shots, indent=2) + "\n")
    print(f"wrote {out} with {len(shots)} shots")


if __name__ == "__main__":
    main()
