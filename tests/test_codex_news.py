"""Run the current editing and subtitle contract against fictional inputs."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/codex-1920s-news"
sys.path.insert(0, str(SKILL / "scripts"))
from preflight import check
from schedule import build
from write_subtitles import render


def fixture(name):
    return json.loads((SKILL / "assets" / f"{name}.example.json").read_text(encoding="utf-8"))


class ProductionClock(unittest.TestCase):
    def setUp(self):
        self.episode, self.timing, self.editorial = map(fixture, ("episode", "timing", "editorial"))

    def timeline(self):
        return build(self.episode, self.timing, self.editorial)

    def test_measured_join_replaces_late_asr_boundary_on_one_clock(self):
        timeline = self.timeline()
        self.assertEqual(timeline["duration_basis"], "fictional_fixture")
        self.assertEqual(timeline["cues"][2]["t1"], 9.2)
        self.assertEqual(timeline["cues"][3]["t0"], 9.2)
        self.assertEqual(next(s["t0"] for s in timeline["secs"] if s["id"] == "showcase"), 9.2)
        self.assertEqual(timeline["request_joins"], [{"next_cue": "B0-0", "t": 9.2}])
        self.assertLess(timeline["dur"] - 13, .3)
        self.assertIn("00:00:09,200 --> 00:00:11,500", render(self.episode, timeline, self.editorial))

    def test_join_crossing_another_sentence_is_rejected(self):
        self.timing["joins"][0]["before_end"] = 3.5
        with self.assertRaisesRegex(ValueError, "neighboring complete lines"):
            self.timeline()

    def test_explicit_plan_and_protected_phrase(self):
        timeline = self.timeline()
        self.episode["subtitle_parts"]["A0"] = ["周末，甲试用了 Lantern", " Bot。她说少填了两次表。"]
        codes = {row["code"] for row in check(self.episode, timeline, self.editorial)["errors"]}
        self.assertIn("PROTECTED_PHRASE_SPLIT", codes)
        with self.assertRaises(ValueError):
            render(self.episode, timeline, self.editorial)

    def test_display_split_preserves_screen_and_exact_time(self):
        self.timing["cues"][1]["display_lines"] = ["周末，甲试用了", "Lantern Bot。"]
        timeline = self.timeline()
        self.assertIn("00:00:04,400 --> 00:00:07,000\n周末，甲试用了\nLantern Bot。",
                      render(self.episode, timeline, self.editorial))
        self.timing["cues"][1]["display_lines"] = ["周末，甲试用了 Lantern", "Bot。"]
        with self.assertRaisesRegex(ValueError, "DISPLAY_SPLITS_PROTECTED_PHRASE"):
            self.timeline()
        self.timing["cues"][1]["display_lines"][0] = "更换台词"
        with self.assertRaisesRegex(ValueError, "DISPLAY_LINES_CHANGED_TEXT"):
            self.timeline()

    def test_reply_claim_requires_evidence(self):
        story = self.editorial["stories"][0]
        story["events"].append({"id": "c", "subject": "乙", "object": "试用感想", "source_ids": ["demo-02"]})
        story["links"] = [{"from": "a", "to": "c", "relation": "response",
                           "bridge_text": "她说少填了两次表。"}]
        with self.assertRaisesRegex(ValueError, "RESPONSE_EVIDENCE_REQUIRED"):
            self.timeline()

    def test_invalid_cues_are_not_retimed_by_guess(self):
        for invalid in (float("nan"), float("inf"), True, -1):
            timing = copy.deepcopy(self.timing)
            timing["cues"][0]["t0"] = invalid
            with self.assertRaises(ValueError):
                build(self.episode, timing, self.editorial)

    def test_cli_case_from_example_through_srt(self):
        def command(tool, *args):
            return subprocess.run([sys.executable, str(SKILL / f"scripts/{tool}.py"),
                                   "--episode", str(SKILL / "assets/episode.example.json"),
                                   "--editorial", str(SKILL / "assets/editorial.example.json"), *args],
                                  check=True, capture_output=True)
        with tempfile.TemporaryDirectory() as tmp:
            timeline, report, srt = [str(Path(tmp) / name) for name in ("timeline.json", "preflight.json", "subtitles.srt")]
            command("schedule", "--timing", str(SKILL / "assets/timing.example.json"), "--out", timeline)
            command("preflight", "--timeline", timeline, "--report", report)
            command("write_subtitles", "--timeline", timeline, "--out", srt)
            self.assertIn("我们下期见。", Path(srt).read_text(encoding="utf-8"))
            self.assertEqual(json.loads(Path(report).read_text(encoding="utf-8"))["sound"], "NOT_CHECKED")


if __name__ == "__main__":
    unittest.main()
