"""Place reviewed cues and measured request boundaries on one program clock."""
import argparse
import json
import math
from pathlib import Path

from preflight import check, finite


def build(episode, timing, editorial):
    fps = timing.get("fps", 24)
    voice_start = timing["voice_start"]
    voice_duration = timing["voice_duration"]
    basis = timing["basis"]
    if type(fps) is not int or fps <= 0 or fps > 60:
        raise ValueError("fps must be an integer in 1..60")
    if not finite(voice_start) or voice_start < 0 or not finite(voice_duration) or voice_duration <= 0:
        raise ValueError("voice_start and voice_duration must specify a finite narration interval")
    if basis not in {"measured_voice", "fictional_fixture"}:
        raise ValueError("explicit timing basis required")

    cues = [dict(cue) for cue in timing["cues"]]
    if not cues or any(not finite(cue.get(k)) for cue in cues for k in ("t0", "t1")):
        raise ValueError("reviewed cues with finite times are required")
    if any(not 0 <= cue["t0"] < cue["t1"] <= voice_duration + .002 for cue in cues):
        raise ValueError("cue times must be relative to and within the voice master")

    indices = {cue["id"]: i for i, cue in enumerate(cues)}
    joins = []
    seen = set()
    for join in timing.get("joins", []):
        cue_id = join["next_cue"]
        i = indices.get(cue_id, 0)
        if not i or cue_id in seen:
            raise ValueError("request join must name a unique cue after the first")
        seen.add(cue_id)
        previous, following = cues[i - 1], cues[i]
        before_end, after_start = join["before_end"], join["after_start"]
        if (previous["line"] == following["line"] or not finite(before_end)
                or not finite(after_start)
                or not previous["t0"] < before_end <= after_start < following["t1"]):
            raise ValueError("measured join must lie between neighboring complete lines")
        cut = (before_end + after_start) / 2
        previous["t1"] = following["t0"] = cut
        joins.append({"next_cue": cue_id, "t": voice_start + cut})

    for cue in cues:
        cue["t0"] += voice_start
        cue["t1"] += voice_start
    duration = math.ceil((voice_start + voice_duration + .22) * fps - 1e-9) / fps
    scenes = []
    if voice_start > 0:
        scenes.append({"id": "opening", "t0": 0})
    line_to_scene = {line["id"]: line["scene"] for line in episode["lines"]}
    for cue in cues:
        scene = line_to_scene.get(cue["line"])
        if not scene:
            raise ValueError("cue must reference a narration line with a scene")
        if not scenes or scene != scenes[-1]["id"]:
            if any(s["id"] == scene for s in scenes):
                raise ValueError("scene cues must form one interval")
            scenes.append({"id": scene, "t0": cue["t0"]})
    for scene, next_scene in zip(scenes, scenes[1:]):
        scene["t1"] = next_scene["t0"]
    scenes[-1]["t1"] = duration
    timeline = {"fps": fps, "dur": duration, "secs": scenes, "cues": cues,
                "voice_start": voice_start, "voice_duration": voice_duration,
                "duration_basis": basis, "request_joins": joins}
    report = check(episode, timeline, editorial)
    if report["errors"]:
        raise ValueError("cue or editorial structure failed: "
                         + ", ".join(row["code"] for row in report["errors"]))
    return timeline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("episode", "timing", "editorial", "out"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    args = parser.parse_args()
    if args.out.resolve() in {args.episode.resolve(), args.timing.resolve(), args.editorial.resolve()}:
        parser.error("timeline output must not overwrite inputs")
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    timeline = build(read(args.episode), read(args.timing), read(args.editorial))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
