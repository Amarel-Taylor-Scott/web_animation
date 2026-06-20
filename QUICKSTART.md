# QUICKSTART

```bash
cd /home/username/code_projects/repos/web_animation
PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python   # has playwright; drives system Chrome
```

## Voxel world devlog series

```bash
$PY voxel_world_series.py list --days 1-8
$PY voxel_world_series.py day 1
$PY voxel_world_series.py status --days 1-40
$PY voxel_world_series.py metadata --days 1-40
$PY voxel_world_series.py calendar --days 1-24 --out voxel_world_masters.json
$PY batch_render_offline.py voxel_world_masters.json
$PY voxel_world_series.py compose --days 1-24
$PY voxel_world_series.py render --day 1 --compose
$PY voxel_world_series.py run --days 1-7
$PY voxel_world_series.py shot --day 1
```

The hook for every rendered post is `Day N of building a world with voxels`.
The 40-day arc moves through floating terrain, settlement, city, and landmark
scenes; days 41+ repeat the arc with a new deterministic seed epoch.

## Watch a scene (live, on the desktop)

Open any `scenes/*.html` in Chrome → F11 → click. UI and cursor hide themselves.
Keys are shown in the HUD (`H` brings it back).

## QA a scene (3-second smoke test)

```bash
$PY record_scene.py scenes/ocean.html --shot-only
# ✓ screenshot output/...png + "console clean", or a FATAL screenshot + reason
```

## Record clips

```bash
# 30s vertical golden-hour ocean for Reels/Shorts
$PY record_scene.py scenes/ocean.html --seconds 30 --size portrait --params "mood=golden&seed=4"

# 45s marble machine playing Canon in D, landscape
$PY record_scene.py scenes/marble-symphony.html --seconds 45 --params "song=canon&seed=7"

# tornado, locked to the inside-the-funnel shot
$PY record_scene.py scenes/tornado.html --seconds 35 --size portrait --params "cam=core"

# new v3 examples: render short vertical explainers
$PY record_scene.py scenes/hurricane-eye.html --seconds 22 --size portrait --params "mode=wall&intensity=1.7&seed=32"
$PY record_scene.py scenes/wildfire-front.html --seconds 22 --size portrait --params "view=ember&wind=1.4&dry=1.25&seed=41"
$PY record_scene.py scenes/reaction-diffusion.html --seconds 24 --size portrait --params "palette=neon&feed=.034&kill=.058&seed=111"
$PY record_scene.py scenes/smoke-fire-field.html --seconds 20 --size portrait --params "mode=vortex&density=1.4&turbulence=1.8&seed=131"
$PY record_scene.py scenes/fabric-simulation.html --seconds 20 --size portrait --params "style=tear&wind=1.5&seed=151"
$PY record_scene.py scenes/ferrofluid-spikes.html --seconds 18 --size portrait --params "mode=storm&spikes=56&strength=1.35&seed=181"
$PY record_scene.py scenes/star-warp-tunnel.html --seconds 18 --size portrait --params "mode=hyperspace&stars=1700&speed=1.35&seed=221"
$PY record_scene.py scenes/hydroelectric-dam.html --seconds 20 --size portrait --params "mode=power&gate=1.2&head=1.35&seed=311"
$PY record_scene.py scenes/raymarched-water.html --seconds 18 --size portrait --params "mode=sunset&quality=1&seed=321"

# storm sea, square crop, keep the raw webm too
$PY record_scene.py scenes/ocean.html --seconds 20 --size square --params "mood=storm" --keep-webm

# highest quality master: render on the real GPU (uses the desktop display)
$PY record_scene.py scenes/ocean.html --seconds 30 --headed
```

Results land in `output/` as `.mp4` (h264 + aac, faststart). The recorder prints the
streams and an audio `mean_volume` so silence bugs are obvious (silence ≈ -90 dB;
healthy scenes sit around -15…-25 dB).

## Per-scene params

Documented in the header comment of each scene file. Cheat sheet:

| Scene | Params |
|---|---|
| marble-symphony | `song=ode\|elise\|canon` `cam=auto\|orbit\|follow` |
| ocean | `mood=golden\|calm\|storm` `cam=auto\|skim\|high\|sunline` |
| tornado | `cam=auto\|chase\|core\|wall` |
| hurricane-eye | `mode=eye\|wall\|satellite` `intensity=1.0` `labels=0\|1` |
| wildfire-front | `view=night\|ember\|satellite` `wind=1.0` `dry=1.0` `labels=0\|1` |
| avalanche | `view=wide\|powder\|slab` `steep=1.0` `snow=1.0` `labels=0\|1` |
| earthquake-fault | `view=cutaway\|city\|waves` `mag=7.2` `stress=1.0` `labels=0\|1` |
| solar-flare | `mode=flare\|cme\|magnetic` `intensity=1.0` `labels=0\|1` |
| jet-engine-cutaway | `mode=cutaway\|afterburner\|airflow` `throttle=1.0` `labels=0\|1` |
| rocket-engine-plumbing | `mode=cycle\|pump\|plume` `throttle=1.0` `labels=0\|1` |
| bridge-resonance | `mode=calm\|resonance\|stress` `wind=1.0` `labels=0\|1` |
| reaction-diffusion | `palette=animal\|coral\|neon` `feed=.037` `kill=.061` `labels=0\|1` |
| traffic-flow | `view=ring\|freeway\|heatmap` `density=.72` `labels=0\|1` |
| smoke-fire-field | `mode=smoke\|fire\|vortex` `density=1.0` `turbulence=1.0` `labels=0\|1` |
| vertex-polygon-morph | `shape=sphere\|torus\|terrain` `detail=30` `mode=wire\|points` `labels=0\|1` |
| fabric-simulation | `style=silk\|flag\|tear` `wind=1.0` `gravity=1.0` `labels=0\|1` |
| helicopter-downwash | `mode=hover\|dust\|rescue` `rpm=1.0` `labels=0\|1` |
| halo-energy-ring | `mode=halo\|portal\|shockwave` `color=cyan\|violet\|gold` `labels=0\|1` |
| ferrofluid-spikes | `mode=macro\|field\|storm` `spikes=56` `strength=1.35` `labels=0\|1` |
| lightning-leader | `mode=single\|fork\|storm` `rods=5` `speed=1.35` `labels=0\|1` |
| pendulum-wave | `mode=wave\|canon\|chaos` `count=32` `energy=1.15` `labels=0\|1` |
| bike-lean-physics | `mode=apex\|fast\|rain` `speed=1.25` `grip=.72` `labels=0\|1` |
| star-warp-tunnel | `mode=calm\|warp\|hyperspace` `stars=1700` `speed=1.35` `labels=0\|1` |
| mine-tunnel-cutaway | `mode=ore\|ventilation\|stress` `depth=1.4` `drill=1.15` `labels=0\|1` |
| rock-crusher-mechanism | `mode=jaw\|hammer\|conveyor` `feed=1.35` `speed=1.2` `labels=0\|1` |
| tower-construction | `mode=steel\|night\|megatower` `floors=48` `speed=1.35` `labels=0\|1` |
| dam-breach-flood | `mode=crack\|breach\|overtop` `water=1.35` `slope=1.2` `labels=0\|1` |
| metal-fatigue-crack | `mode=beam\|bolt\|turbine` `load=1.45` `cycles=1.35` `labels=0\|1` |
| ecosystem-agents | `mode=balance\|boom\|collapse` `agents=100` `food=1.1` `labels=0\|1` |
| tactical-strategy-map | `mode=flank\|supply\|encircle` `units=22` `tempo=1.25` `labels=0\|1` |
| market-economy-flow | `mode=equilibrium\|shortage\|boom` `demand=1.25` `supply=.8` `labels=0\|1` |
| hydroelectric-dam | `mode=power\|spillway\|drought` `gate=1.2` `head=1.35` `labels=0\|1` |
| raymarched-water | `mode=sunset\|storm\|moon` `quality=1` `labels=0\|1` |
| solar-system | `planet=mercury…neptune` `cam=auto\|grand\|tour` `speed=1.0` |
| lorenz-attractor | `cam=auto\|orbit\|top` |
| all | `seed=N` `hud=0\|1` `brand=TEXT` `autostart=1` |

## Host etiquette

One recording at a time (headless Chrome ≈ 0.5–1 GB; this box runs tight on RAM —
check `free -g` if other heavy work is running). `--headed` takes over the visible
desktop while it records.
