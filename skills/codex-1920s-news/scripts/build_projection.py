"""Build a self-contained Canvas player from a reviewed timeline and scene code."""
import argparse
from datetime import date
import json
from pathlib import Path
import shutil

from schedule import build

ASSETS = Path(__file__).resolve().parents[1] / "assets"
KIT = ASSETS / "projection"
CUTS = {"cut", "wipe", "sweep", "blinds", "iris", "roller"}
FONTS = {"Limelight": "Limelight", "Oswald": "Oswald", "Sans": "NotoSansSC", "Serif": "NotoSerifSC"}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def plan(timeline, edition):
    date.fromisoformat(edition["date"])
    opening, *stories = timeline["secs"]
    if timeline["fps"] != 24 or opening["id"] != "opening" or not stories:
        raise ValueError("Expected a 24 fps timeline with an opening and stories")
    shots = edition["shots"]
    ids = [scene["id"] for scene in stories]
    if set(ids) != set(shots) or len(ids) != len(shots):
        raise ValueError("Use one shot per story ID in timeline.json")
    for i, scene in enumerate(stories):
        shot = shots[scene["id"]]
        if shot["transition"] not in CUTS or (i == 0 and shot["transition"] != "cut"):
            raise ValueError(f"Invalid incoming transition for {scene['id']}")
        if type(shot["footage"]) is not bool:
            raise ValueError("footage must be a boolean")
        scene = dict(scene, transition=shot["transition"], footage=shot["footage"])
        stories[i] = scene
    return dict(timeline, secs=stories, intro=opening["t1"])


def js(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")


def assemble(root):
    target = root / "index.html"
    edition = load(root / "edition.json")
    timeline = plan(load(root / "timeline.json"), edition)
    fonts = []
    for family, name in FONTS.items():
        if (root / "fonts" / f"{name}.ttf").is_file():
            fonts.append(f"@font-face{{font-family:{family};src:url(fonts/{name}.ttf)}}")
    parts = [
        read(KIT / "base.html").replace("/* fonts */", "\n".join(fonts)),
        f"const TL={js(timeline)},edition={js(edition)};window.DUR=TL.dur;",
        "await Promise.all([...document.fonts].map(f=>f.load()));",
        read(ASSETS / "guards.mjs"), read(KIT / "cameo.mjs"),
        read(KIT / "projection.js"), read(KIT / "press.js"), read(KIT / "intro.js"),
        read(root / "scenes.js"), read(KIT / "render.js"), "</script></body></html>",
    ]
    with target.open("x", encoding="utf-8") as page:
        page.write("\n".join(parts))
    return target


def demo(root):
    root.mkdir(parents=True, exist_ok=False)
    inputs = [load(ASSETS / f"{name}.example.json") for name in ("episode", "timing", "editorial")]
    timeline = build(*inputs)
    (root / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("edition.json", "scenes.js"):
        shutil.copyfile(KIT / name, root / name)
    return assemble(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--demo", action="store_true", help="Create a new example directory")
    args = parser.parse_args()
    print((demo if args.demo else assemble)(args.project.resolve()))
