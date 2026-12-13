import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/codex-1920s-news"
sys.path.insert(0, str(SKILL / "scripts"))
from build_projection import assemble, demo, load, plan


class Projection(unittest.TestCase):
    def test_demo_and_rebuild(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "demo"
            page = demo(root)
            self.assertGreater(page.stat().st_size, 0)
            with self.assertRaises(FileExistsError):
                assemble(root)
            clock = load(root / "timeline.json")
            edition = load(root / "edition.json")
            player = plan(clock, edition)
            self.assertEqual(player["secs"][0]["t0"], player["intro"])
            self.assertEqual(player["secs"][-1]["t1"], clock["dur"])
            self.assertEqual(player["cues"], clock["cues"])
            self.assertEqual(clock["secs"][0]["id"], "opening")
            self.assertTrue(all(scene["id"] != "opening" for scene in player["secs"]))
            self.assertEqual([scene["id"] for scene in player["secs"]], ["workbench", "showcase"])
            shot = edition["shots"]["showcase"]
            for effect in ("cut", "iris", "wipe", "roller", "sweep", "blinds"):
                shot["transition"] = effect
                self.assertEqual(plan(clock, edition)["secs"][1]["transition"], effect)
            shot["transition"] = "unknown"
            with self.assertRaises(ValueError):
                plan(clock, edition)
            del edition["shots"]["showcase"]
            with self.assertRaises(ValueError):
                plan(clock, edition)


@unittest.skipUnless(sys.version_info >= (3, 11) and shutil.which("ffmpeg")
                     and importlib.util.find_spec("numpy"), "Requires Python 3.11+, FFmpeg and NumPy")
class Soundtrack(unittest.TestCase):
    def test_encoded_mix_and_missing_music(self):
        from soundtrack import mix, audit

        def ffmpeg(*args):
            subprocess.run(["ffmpeg", "-v", "error", "-n", *args], check=True)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "audio"
            audio.mkdir()
            voice = audio / "voice-stem.wav"
            source = root / "theme.wav"
            tl = {"dur": 6, "voice_start": 3, "music_ramps": [[3.5, 5, -1.9]]}
            ffmpeg("-f", "lavfi", "-i", "sine=440:r=48000:d=3", "-af", "adelay=3000:all=1", "-ac", "2", voice)
            ffmpeg("-f", "lavfi", "-i", "sine=220:r=48000:d=6", "-ac", "2", source)
            report = mix(root, tl, source, 13.4)
            self.assertAlmostEqual(report["voice_level"] - report["music_level"], 13.4, delta=.2)
            with self.assertRaises(FileExistsError):
                mix(root, tl, source, 13.4)
            for track, padded in [(audio / "mix.wav", True), (voice, False)]:
                video = root / (track.stem + ".mp4")
                frame = "color=white:s=384x216:r=24:d=6"
                if padded:
                    frame += ",drawbox=x=0:y=0:w=44:h=216:t=fill:c=black,drawbox=x=340:y=0:w=44:h=216:t=fill:c=black"
                ffmpeg("-f", "lavfi", "-i", frame, "-i", track, "-c:v", "libx264", "-c:a", "aac", video)
                result = audit(root, tl, source, video)
                self.assertEqual(result["full_listening"], "NOT_CHECKED")
                if padded:
                    self.assertEqual(result["review"], [])
                else:
                    self.assertIn("encoded_music_vs_stems", result["review"])
                    self.assertIn("projection_gate", result["review"])
