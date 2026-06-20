#!/usr/bin/env python3
"""Scene-contract smoke test — no browser, no deps, just the standard library.

Every file in ``scenes/*.html`` is a self-contained "film" that the Playwright
recorder drives through a fixed harness contract (see ``README.md`` and
``CLAUDE.md``). If a scene drops one of these hooks, the recorder silently
records black / hangs waiting for a signal that never arrives. This test makes
the contract executable so a broken scene fails in CI instead of in a render.

For every ``scenes/*.html`` we assert it:

  * signals readiness         -> ``window.__READY__``  (render loop is live)
  * exposes a start handle     -> ``window.__start``     (recorder begins playback)
  * honours headless autostart -> reads the ``autostart`` URL param

These three are the *universal* contract every scene must honour — both the
three.js/WebGL scenes and the pure Canvas-2D ones (the vendored three.js stack
is only loaded by the scenes that actually need it).

Run it with any Python 3:  ``python3 -m unittest discover -s tests``
or directly:               ``python3 tests/test_scene_contract.py``
"""

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCENES_DIR = REPO_ROOT / "scenes"

# (substring that MUST appear in every scene, human-readable reason)
REQUIRED_HOOKS = [
    ("window.__READY__", "must signal window.__READY__ when the render loop is live"),
    ("window.__start", "must expose window.__start() so the recorder can begin playback"),
    ("autostart", "must honour the ?autostart=1 URL param for headless recording"),
]


def _scene_files():
    return sorted(SCENES_DIR.glob("*.html"))


class TestSceneContract(unittest.TestCase):
    def test_scenes_directory_is_populated(self):
        scenes = _scene_files()
        self.assertTrue(scenes, f"no scenes found under {SCENES_DIR}")

    def test_every_scene_honours_the_harness_contract(self):
        scenes = _scene_files()
        self.assertTrue(scenes, f"no scenes found under {SCENES_DIR}")
        failures = []
        for scene in scenes:
            html = scene.read_text(encoding="utf-8", errors="replace")
            for needle, reason in REQUIRED_HOOKS:
                if needle not in html:
                    failures.append(f"{scene.name}: {reason} (missing '{needle}')")
        self.assertEqual(
            failures,
            [],
            "scene-contract violations:\n  " + "\n  ".join(failures),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
