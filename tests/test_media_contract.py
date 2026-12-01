"""Fresh synthetic MP4 checks, independent of creative or listening acceptance."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/codex-1920s-news/scripts"
sys.path.insert(0, str(SCRIPTS))
from inspect_video import inspect, sample_frames


class ReviewSamples(unittest.TestCase):
    def test_missing_fresh_frame_cannot_use_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            images = Path(directory)
            previous = images / "00001.png"
            previous.write_bytes(b"previous render")
            with patch("inspect_video.run"), self.assertRaisesRegex(RuntimeError, "00001.png"):
                sample_frames(Path("fixture.mp4"), images, {"fps": 24, "frames": 1}, {})
            self.assertEqual(previous.read_bytes(), b"previous render")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe required")
class MediaContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name)
        cls.video = cls.path / "synthetic.mp4"
        cls.generate(cls.video, True, True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @staticmethod
    def generate(path, color, fast):
        args = ["ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", "color=c=black:size=320x180:rate=24:duration=1",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-af", "loudnorm=I=-20:TP=-1.5:LRA=11", "-ac", "2", "-c:a", "aac"]
        if color:
            args.extend(["-vf", "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"])
        if fast:
            args.extend(["-movflags", "+faststart"])
        subprocess.run([*args, str(path)], check=True)

    def test_frame_color_faststart_and_not_checked_categories(self):
        report = inspect(self.video, width=320, height=180)
        self.assertEqual(report["technical"]["status"], "PASS")
        self.assertEqual(report["frames"], 24)
        self.assertEqual(report["technical"]["bad_color_frames"], 0)
        self.assertTrue(report["technical"]["faststart"])
        self.assertEqual(len(report["sha256"]), 64)
        for key in ("content", "visual", "sound"):
            self.assertEqual(report[key]["status"], "NOT_CHECKED")

    def test_missing_color_and_late_moov_fail_independently(self):
        no_color = self.path / "untagged.mp4"
        late_index = self.path / "late-index.mp4"
        self.generate(no_color, False, True)
        self.generate(late_index, True, False)
        a = inspect(no_color, width=320, height=180)["technical"]
        b = inspect(late_index, width=320, height=180)["technical"]
        self.assertEqual(a["status"], "FAIL")
        self.assertEqual(a["bad_color_frames"], 24)
        self.assertTrue(a["faststart"])
        self.assertEqual(b["status"], "FAIL")
        self.assertEqual(b["bad_color_frames"], 0)
        self.assertFalse(b["faststart"])

    def test_default_dimensions_and_wrong_fps_fail(self):
        self.assertIn("expected 1920x1080", inspect(self.video)["technical"]["issues"])
        report = inspect(self.video, fps=25, width=320, height=180)
        self.assertIn("unexpected fps", report["technical"]["issues"])

    def test_cli_report_and_real_encoded_samples(self):
        timeline = self.path / "timeline.json"
        report = self.path / "technical.json"
        frames = self.path / "review"
        timeline.write_text(json.dumps({"dur": 1, "secs": [{"t0": .4}],
                                        "host_appearances": [{"t0": .6, "t1": .85}]}), encoding="utf-8")
        subprocess.run([sys.executable, str(SCRIPTS / "inspect_video.py"), str(self.video),
                        "--width", "320", "--height", "180", "--timeline", str(timeline),
                        "--out", str(report), "--frames", str(frames)], check=True, capture_output=True)
        records = json.loads(report.read_text(encoding="utf-8"))["frame_samples"]
        self.assertEqual(records[0]["time"], 0)
        self.assertAlmostEqual(records[-1]["time"], 23 / 24)
        self.assertGreater(len(records), 8)
        self.assertTrue(all(Path(row["file"]).is_file() for row in records))


if __name__ == "__main__":
    unittest.main()
