#!/usr/bin/env python3
"""Create review metadata for generated MP4 batches.

The GitHub faceless-video automation projects are strongest around the
production wrapper: script, caption, metadata, scheduling, and status tracking.
This script adds that layer around this repo's locally generated WebGL clips.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from urllib.parse import parse_qs


HERE = Path(__file__).resolve().parent
OUT = HERE / "output"


HASHTAGS = {
    "physics": "#physics #simulation #threejs #satisfying",
    "weather": "#weather #simulation #storm #science",
    "market": "#stockmarket #trading #dataviz #simulation",
    "cta": "#aitools #contentcreator #automation #learnmore",
    "ocean": "#water #simulation #threejs #cinematic",
    "machine": "#engineering #megamachines #simulation #cutaway",
    "nature": "#nature #science #simulation #generativeart",
    "space": "#space #simulation #visualization #threejs",
    "game": "#gameart #simulation #webgl #creativecoding",
    "abstract": "#generativeart #creativecoding #visuals #loop",
    "spacebattle": "#scifi #space #spacebattle #threejs #animation",
    "raytrace": "#raytracing #shaders #webgl #generativeart #oddlysatisfying",
}

ADVANCED_RENDER_HOOKS = {
    "rt": "A real raytracer, running live in a browser.",
    "lm": "Liquid chrome from a single math formula.",
    "bh": "This is what gravity does to light.",
    "cl": "Flying through clouds that don't exist.",
}

SPACE_BATTLE_HOOKS = {
    "flak": "In space, the flak curtain is the only wall.",
    "pdc": "Point defense gets three seconds to matter.",
    "torpedo": "Watch the torpedo spread curve in.",
    "broadside": "Railgun broadsides, exchanged in silence.",
    "debris": "After the battle, the debris keeps drifting.",
    "jump": "The fleet jumps — the light arrives late.",
    "orbit": "A fleet action in low orbit, over a quiet world.",
    "ring": "They took the fight into the rings.",
}


def category_for(shot: dict) -> str:
    text = f"{shot.get('name','')} {shot.get('scene','')} {shot.get('params','')}".lower()
    if "spacebattle" in text or "space-battle" in text or "fleet" in text:
        return "spacebattle"
    if "advrender" in text or "raytrace" in text or "liquid-metal" in text or "black-hole" in text or "cloud-flythrough" in text:
        return "raytrace"
    if "weather" in text or "tornado" in text or "hurricane" in text or "storm" in text:
        return "weather"
    if "market" in text or "stock" in text or "trading" in text or "economy" in text:
        return "market"
    if "cta" in text or "signup" in text or "vacation" in text or "sleep" in text or "shop" in text:
        return "cta"
    if "ocean" in text or "water" in text or "underwater" in text or "dam" in text or "watershed" in text:
        return "ocean"
    if "solar" in text or "lorenz" in text or "star" in text or "space" in text:
        return "space"
    if "engine" in text or "crusher" in text or "construction" in text or "bridge" in text or "metal" in text:
        return "machine"
    if "seed" in text or "ecosystem" in text or "reaction" in text or "wildfire" in text or "avalanche" in text:
        return "nature"
    if "runner" in text or "voxel" in text or "tactical" in text:
        return "game"
    if "physics" in text or any(k in text for k in ["rigid", "marble", "domino", "fluid", "cloth", "vehicle", "jenga", "gravity"]):
        return "physics"
    return "abstract"


def clean_title(name: str) -> str:
    parts = name.split("-", 2)
    core = parts[-1] if len(parts) >= 3 else name
    return core.replace("-", " ").title()


def params_map(params: str) -> dict[str, str]:
    parsed = parse_qs(params or "", keep_blank_values=True)
    return {k: v[-1] if v else "" for k, v in parsed.items()}


def hook_for(shot: dict, category: str) -> str:
    p = params_map(shot.get("params", ""))
    scenario = p.get("scenario") or p.get("mode") or p.get("goal") or p.get("mood") or p.get("cam")
    title = clean_title(shot.get("name", "clip"))
    if category == "spacebattle":
        return SPACE_BATTLE_HOOKS.get(scenario, "An original fleet engagement, rendered in the browser.")
    if category == "raytrace":
        parts = shot.get("name", "").split("-")
        key = parts[2] if len(parts) > 2 else ""
        return ADVANCED_RENDER_HOOKS.get(key, "Real-time rendering, no footage — just math.")
    if category == "weather":
        return f"What would this {scenario or 'storm'} look like from inside?"
    if category == "market":
        return "Watch the 200 DMA signal form in a synthetic market."
    if category == "cta":
        goal = p.get("goal", "learn")
        if goal == "signup":
            return "A simple prompt system beats starting from a blank page."
        if goal == "sleep":
            return "Your night reset starts with one calmer routine."
        if goal == "vacation":
            return "This is your sign to plan the escape."
        return f"One clear action: {p.get('cta', 'learn more')}."
    if category == "ocean":
        return "Browser-built water, rendered as a social clip."
    if category == "machine":
        return "The machine makes more sense when you can see inside it."
    if category == "space":
        return "Space physics becomes easier when it moves."
    if category == "nature":
        return "Nature is an algorithm you can watch unfold."
    if category == "game":
        return "This looks like a game, but it is a simulation."
    if category == "physics":
        return "Physics looks fake when the simulation is working."
    return f"Generative visual: {title}."


def cta_for(shot: dict, category: str) -> str:
    p = params_map(shot.get("params", ""))
    if category == "cta":
        brand = p.get("brand", "LuxePrompting")
        url = p.get("url", "LuxePrompting.com")
        cta = p.get("cta", "Learn more")
        return f"{cta} at {url} ({brand})."
    if category == "spacebattle":
        return "Follow for the rest of the fleet engagement series."
    if category == "raytrace":
        return "Follow for more real-time rendering experiments."
    if category in {"physics", "weather", "machine", "space", "nature"}:
        return "Follow for more browser-built simulations."
    if category == "market":
        return "Save this as a synthetic indicator explainer."
    return "Comment what to simulate next."


def row_for(shot: dict, calendar: Path) -> dict:
    name = shot["name"]
    category = category_for(shot)
    mp4 = OUT / f"{name}.mp4"
    hook = hook_for(shot, category)
    cta = cta_for(shot, category)
    caption = f"{hook} {cta}"
    return {
        "status": "ready" if mp4.exists() and mp4.stat().st_size > 0 else "pending",
        "name": name,
        "calendar": calendar.name,
        "category": category,
        "title": clean_title(name),
        "hook": hook,
        "caption": caption,
        "hashtags": HASHTAGS[category],
        "cta": cta,
        "mp4": str(mp4.relative_to(HERE)),
        "scene": shot.get("scene", ""),
        "params": shot.get("params", ""),
        "seconds": shot.get("seconds", ""),
        "size": shot.get("size", "portrait"),
    }


def main() -> None:
    calendars = [
        HERE / "review_3d_200_batch.json",
        HERE / "review_more3d_200_batch.json",
        HERE / "space_battle_v14_batch.json",
        HERE / "advanced_render_v1_batch.json",
    ]
    rows = []
    for calendar in calendars:
        if not calendar.exists():
            continue
        for shot in json.loads(calendar.read_text()):
            rows.append(row_for(shot, calendar))

    OUT.mkdir(exist_ok=True)
    csv_path = OUT / "social_review_sheet.csv"
    json_path = OUT / "social_review_sheet.json"
    fields = [
        "status", "name", "calendar", "category", "title", "hook",
        "caption", "hashtags", "cta", "mp4", "scene", "params", "seconds", "size",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    json_path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    ready = sum(1 for r in rows if r["status"] == "ready")
    print(f"wrote {csv_path} and {json_path}")
    print(f"{ready}/{len(rows)} clips ready")


if __name__ == "__main__":
    main()
