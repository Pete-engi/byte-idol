import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from quickjob import plan, profiles


class CommunityTests(unittest.TestCase):
    def test_six_styles(self):
        self.assertEqual(len(profiles), 6)
        for voice in profiles:
            job = plan("Bright pop 112 BPM", voice, 45)
            self.assertEqual((job["singer"], job["bpm"], job["seconds"]), (voice, 112, 45))

    def test_instrumental(self):
        self.assertFalse(plan("sung by Kai", "Instrumental")["singer"])
        self.assertFalse(plan("no vocals", next(iter(profiles)))["auto"])

    def test_bounds(self):
        for prompt in ("", "pop 999 BPM", "pop 5 minutes"):
            with self.assertRaises(ValueError):
                plan(prompt, "Instrumental")

    @unittest.skipUnless((ROOT / "app.zip").exists(), "build first")
    def test_installer(self):
        with zipfile.ZipFile(ROOT / "app.zip") as archive:
            names = set(archive.namelist())
            self.assertIsNone(archive.testzip())
            self.assertTrue({"LICENSE", "THIRD_PARTY.md", "PRIVACY.md"} <= names)
            self.assertTrue(any(n.endswith("/LICENSE-MIT") for n in names))
            self.assertTrue(any(n.endswith("/LICENSE-APACHE") for n in names))
            for name in names:
                self.assertNotIn("SoulX-Singer-main", name)
                self.assertNotIn("..", Path(name).parts)
                self.assertNotIn(Path(name).suffix.lower(), {
                    ".wav", ".mp3", ".flac", ".pt", ".safetensors", ".log", ".env"
                })
