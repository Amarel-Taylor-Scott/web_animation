# CLAUDE.md — agent notes for web_animation

Purpose: cinematic single-file browser scenes + a recorder that captures them
(video AND their generated audio) to social-ready MP4. Read `README.md` for the
architecture and the scene catalog before inventing new scene concepts.

## Hard conventions (breaking these breaks the recorder)

- Every scene is ONE self-contained HTML in `scenes/`, started from
  `scenes/_template.html`. No build step, no npm, no external assets.
- three.js loads from `../vendor/three.r128.min.js` FIRST; CDN is fallback only.
  Do not add UN-vendored dependencies (fonts are the tolerated exception — they
  degrade gracefully offline).
- `../vendor/three.r128.extras.js` (load AFTER core) provides THREE.EffectComposer/
  RenderPass/ShaderPass/UnrealBloomPass, THREE.Water, THREE.Sky, THREE.Reflector,
  THREE.SimplexNoise — version-matched to r128, script-tag, file:// safe. Scenes
  using them must degrade gracefully if the file is missing (check
  `typeof THREE.UnrealBloomPass!=='undefined'`; see neon-metropolis). With a
  composer, call `composer.render()` in renderFrame and `composer.setSize` on resize.
- More vendored script-tag libs (all file:// safe, see
  `references/threejs_world_libs.json` for gotchas): `three.r128.water2.js`
  (flow water — OVERWRITES THREE.Water, load extras' ocean Water or this, not
  both), `cannon.min.js` / `oimo.min.js` (real rigid-body physics — step with
  fixed dt so fixedstep stays deterministic), `three.terrain.min.js`,
  `three-nebula.js` (global `Nebula`). Same graceful-degradation rule applies.
- The ESM tier (`vendor/three.module.r160.min.js`, `vendor/ez-tree.esm.js`) needs an
  http origin — module scripts are CORS-blocked on file://. Do NOT write module
  scenes until the recorders grow a `--serve` flag (localhost http.server). r128
  script-tag scenes remain the default.
- Honor the harness contract: `?autostart=1`, `?seed=`, `?hud=0`, `?brand=`,
  `window.__start()`, `window.__READY__=true` once the loop runs,
  `window.__FATAL__='REASON'` via `showFatal()` when the scene cannot run.
- All audio is synthesized in-page and must route through nodes that `connect()`
  to `ctx.destination` (the recorder's tap patches `AudioNode.connect`); create
  the AudioContext inside `start()`, never at parse time.
- Textures: procedural CanvasTexture only. Points need a radial-gradient
  sprite map or they render as squares.
- ShaderMaterial + scene.fog: set `fog:false` (or include fogColor/fogDensity
  uniforms) — r128 crashes writing fog uniforms that don't exist. Symptom:
  --shot-only times out waiting for __READY__.
- Scenes lit only by shaders need explicit lights the moment a Standard/Lambert
  mesh enters (storm-sea-ship learned this — the ship rendered black).
- Explosions/fireballs: never a solid additive-blended sphere mesh — a flat
  MeshBasicMaterial sphere renders as a uniform occluding-looking disc. Use a
  radial-gradient Sprite (white core → orange → transparent) + flash + sparks
  (space-battle-3d learned this).
- Portrait top-down "tactical" cams: roll the camera (`camera.up.set(1,0,0)`)
  so the action's long axis maps to the screen's long axis, else both sides of
  the scene fall outside the narrow horizontal FOV.
- Canvas-texture gradients (nebulae etc.): keep blob radius + center inside the
  canvas bounds or the clipped edge shows as a faint square seam on sprites.
- Heavy fragment-shader scenes (raymarch/raytrace/volumetrics): render into a
  low-res FBO and upscale-blit to the full-res canvas, and ADAPT the FBO scale
  to hold ~24+ fps (start ~.3, grow when fast). The canvas stays full-size so
  recordings stay 720p/1080p even on SwiftShader. Pattern lives in
  raytrace-spheres / liquid-metal / black-hole-lensing / cloud-flythrough.
- Volumetric/inside-a-medium scenes: put the camera OUTSIDE/above the medium
  looking across its surface (or carve a tracked corridor) — a camera inside
  uniform fog renders featureless mush (cloud-flythrough learned this).
- REALTIME CAPTURE STUTTERS when the scene renders slower than the recording
  fps (SwiftShader + VP9 encode share the CPU): canvas.captureStream just
  repeats the last frame, baking judder into the file (a 75s 1080p capture once
  shipped 89 unique frames out of 4498). Public/master clips MUST go through
  render_scene_offline.py (offline frame-stepping via `?fixedstep=1` +
  `window.__tick(dt)`, audio muxed from a tiny-canvas realtime pass). Drafts
  via record_scene.py are fine at `--fps 30`. Verify any postable file with
  `ffmpeg -vf mpdecimate`: unique frames must be ≈ the container frame count.
- New scenes should implement the fixedstep hook: factor the per-frame work
  into `renderFrame(dt|t)`, add `window.__tick=(dt)=>{elapsed+=dt;renderFrame(…)}`,
  skip the rAF loop when `?fixedstep=1`, and create the GL context/renderer
  with `preserveDrawingBuffer:FIXED` (toDataURL needs it). `_template.html`
  already carries the pattern — copy from there. 15 scenes support it (the
  shader engines, space-battle, marble, ocean, tornado, tempest, solar-system,
  lorenz, physics-3d-world, weather-phenomena-3d, stock-market-3d).
- The standing master set is `masters_v1.json` → `batch_render_offline.py`
  (skip-if-exists + auto-gate per clip). Compose for posting with
  `compose_clip.py` (hook/CTA/brand overlays — PIL text, no drawtext here).

## Verifying work (always do this before declaring a scene done)

```bash
PY=/home/username/code_projects/repos/image_gen_v1/.venv/bin/python
$PY record_scene.py scenes/<scene>.html --shot-only            # console must be clean
$PY record_scene.py scenes/<scene>.html --seconds 10           # then LOOK at the mp4/png
```

View the screenshot (Read tool) — "console clean" does not mean "looks right".
Check several `cam=`/`mood=` variants; the first frame must already look good
(pre-roll sims that need warm-up — see lorenz-attractor/tornado).
Audio check: recorder prints `mean_volume` (~-90 dB ⇒ the scene is silent — bug).

## Environment facts

- Playwright lives in `image_gen_v1`'s venv (above) and drives system
  `google-chrome`; headless WebGL works via `--enable-unsafe-swiftshader`
  (already passed by record_scene.py). There is no playwright-bundled chromium.
- mp4 transcode uses playwright's bundled ffmpeg (`~/.cache/ms-playwright/ffmpeg-*`).
- One Chrome at a time — host RAM is tight (see root CLAUDE.md / memory).
- This folder only WRITES files. Posting/emailing recordings goes through the
  guardrailed pipelines elsewhere; never wire posting in here.
- DOM overlays don't appear in `--mode av` recordings (canvas-only). In-canvas
  text (solar-system nameplate pattern) is the way to put words on screen.
