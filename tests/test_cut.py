import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cut


class CutTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/cut.py"), *args],
                                cwd=self.folder, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def test_master(self):
        shots, rate, size = cut.load(cut.EXAMPLE)
        self.assertEqual((len(shots), str(rate), size), (23, "60000/1001", (1080, 1080)))
        self.assertEqual(shots[-1]["end"], 1561)
        self.assertEqual(shots[8]["id"], "witness")
        self.assertEqual(shots[8]["first"], 767)
        self.assertEqual(shots[8]["frames"], 42)

    def test_timeline(self):
        for duration, fps, count in [(12, "30", 360), (10, "24", 240), (15, "30000/1001", 450)]:
            shots, rate, _ = cut.load(cut.EXAMPLE, duration, fps)
            self.assertEqual(sum(s["end"]-s["first"] for s in shots), count)
            self.assertTrue(all(0 <= s["frames"] <= s["end"]-s["first"] for s in shots))
            self.assertTrue(all(a["end"] == b["first"] for a, b in zip(shots, shots[1:])))
            f = io.StringIO()
            cut.plan(shots, rate, f, demo=True, soft=True)
            rows = list(csv.DictReader(io.StringIO(f.getvalue())))
            self.assertEqual(rows[-1]["source"], "charcoal")
            self.assertEqual(rows[4]["cut"], "dissolve")
            self.assertEqual(rows[4]["source"], "demo")

    def test_invalid_inputs(self):
        for options in [dict(duration=-5), dict(size="215x384"), dict(fps="0"), dict(duration=.1)]:
            with self.assertRaises(ValueError):
                cut.load(cut.EXAMPLE, **options)
        project = json.loads(cut.EXAMPLE.read_text(encoding="utf-8"))
        project["shots"][1]["id"] = "arena"
        bad = self.folder / "bad.json"
        bad.write_text(json.dumps(project), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            cut.load(bad)

    def test_protect_outputs(self):
        self.cli("--plan", "cuts.csv")
        path = self.folder / "cuts.csv"
        before = path.read_bytes()
        self.assertIn("already exists", self.cli("--plan", "cuts.csv", "--fps", "30", ok=False).stderr)
        self.assertEqual(before, path.read_bytes())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Need FFmpeg tools")
    def test_render(self):
        from PIL import Image
        self.assertIn("Assign media", self.cli("--out", "missing.mp4", ok=False).stderr)
        self.assertFalse((self.folder / "missing.mp4").exists())
        self.cli("--demo", "--size", "90x160", "--fps", "24", "--duration", "8", "--out", "demo.mp4")
        Image.new("RGB", (100, 100), "#4ca08e").save(self.folder / "photo.png")
        with wave.open(str(self.folder / "mix.wav"), "wb") as audio:
            audio.setparams((1, 2, 44100, 0, "NONE", "NONE"))
            audio.writeframes(bytes(44100))
        config = {"duration": 2, "size": "160x90", "fps": 24, "shots": [
            {"id": "first", "start": 0}, {"id": "second", "cut": "dissolve", "start": 1}],
            "media": {"first": {"file": "demo.mp4", "in": 1.4},
                      "second": {"file": "photo.png", "zoom": 1.1, "focus": [.4, .8]}}}
        (self.folder / "project.json").write_text(json.dumps(config), encoding="utf-8")
        self.cli("--config", "project.json", "--soft", "--audio", "mix.wav", "--out", "clip.mp4")
        for path, count, types in (("demo.mp4", 192, ["video"]), ("clip.mp4", 48, ["video", "audio"])):
            info = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json",
                                            str(self.folder / path)])
            streams = json.loads(info)["streams"]
            self.assertEqual([s["codec_type"] for s in streams], types)
            self.assertEqual(int(streams[0]["nb_frames"]), count)
            self.assertAlmostEqual(float(streams[-1]["duration"]), count/24, delta=.05)


if __name__ == "__main__":
    unittest.main()
