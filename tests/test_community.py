import sys
import unittest
import zipfile
import xml.etree.ElementTree as ET
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from quickjob import plan, profiles
from phrasing import layout, parse_lines, delivery, link_short_lines, performance_text
from lyric_check import compare, selection, words


class CommunityTests(unittest.TestCase):
    def test_rephrase_preserves_words_and_sections(self):
        sheet = "[Verse]\nYou held the light\nI turned the key\nOh my\n[Chorus]\nRoll on\nRoll on"
        linked = link_short_lines(sheet)
        self.assertEqual(words(sheet), words(linked))
        self.assertIn('light I turned', linked)
        self.assertIn('Oh my\n[Chorus]\nRoll on Roll on', linked)

    def test_intentional_chorus_and_punctuation(self):
        sheet = "[Chorus]\nWe’re home!\n[Verse 2]\nHold on\n[Chorus]\nWe're home."
        self.assertEqual(compare(sheet, "were home hold on we're home")['changes'], [])
        self.assertGreater(compare(sheet, "we're home hold on")['cost'], 0)

    def test_missing_line_and_repetition(self):
        sheet = "[Verse]\nYou held the light\nI turned the key\nThat old blue truck"
        missing = compare(sheet, "You held the light that old blue truck")
        repeat = compare(sheet, "You held the light I turned the key I turned the key that old blue truck")
        near = compare(sheet, "You held the light I turned a key that old blue truck")
        self.assertEqual(missing['changes'][0]['expected'], 'i turned the key')
        self.assertEqual(repeat['changes'][0]['heard'], 'i turned the key')
        self.assertEqual(selection([missing, near, repeat])['selected'], 1)
        self.assertEqual(selection([near, compare(sheet, sheet)])['selected'], 1)

    def test_single_word_drop(self):
        diff = compare("We don't push her anymore", "We dont push anymore")
        self.assertEqual(diff['changes'][0]['expected'], 'her')
        self.assertGreater(compare('the whole line', '')['cost'], diff['cost'])

    def test_phrases_leave_room_for_cadence(self):
        for bpm in (68, 88, 104, 120):
            for seconds in (15, 30, 45, 90, 120, 180, 240):
                job = dict(seconds=seconds, bpm=bpm)
                order, counts = layout(job)
                self.assertLessEqual(sum(counts[k] for k in order), max(2, int(seconds*bpm/480)))
                hook, other = layout(dict(job, hook=True))
                self.assertEqual(hook[0], 'Chorus')
                self.assertCountEqual(order, hook)
                self.assertEqual(counts, other)

    def test_short_form(self):
        job = dict(seconds=45, bpm=88)
        self.assertEqual(layout(job)[1], {'Verse 1': 3, 'Chorus': 3})
        self.assertIn('first bar', delivery(job))
        self.assertEqual(layout(dict(job, seconds=15))[1], {'Chorus': 2})

    def test_singer_diction(self):
        cues = {delivery(dict(seconds=35, singer=name)) for name in profiles}
        self.assertEqual(len(cues), len(profiles))
        self.assertNotIn('first bar', delivery(dict(seconds=90)))
        self.assertEqual(words('Good night!'), words('goodnight'))
        self.assertNotEqual(words('good night night'), words('goodnight'))

    def test_short_retry_preserves_words_and_repeats(self):
        sheet = '[Verse 1]\nI saw you standing there\n[Chorus]\nCome back to me tonight\nCome back to me tonight'
        self.assertEqual(performance_text(sheet, 35, 0), sheet)
        for attempt in (1, 2):
            sung = performance_text(sheet, 35, attempt)
            self.assertEqual(words(sung), words(sheet))
            self.assertTrue(sung.endswith('[Outro]'))
        self.assertTrue(performance_text(sheet, 35, 1).startswith('[Chorus]'))
        self.assertIn('tonight.', performance_text(sheet, 35, 2))
        self.assertIn('[Verse 1]', performance_text(sheet, 90, 1))
        self.assertIn('[Bridge]', performance_text(sheet + '\n[Bridge]', 35, 1))

    def test_writer_cleanup(self):
        raw = '[Verse 1]\n3 lines\n- First light\nFirst light\n(second guitar)\n2. Last night\n[Chorus]\nHold on\nHold on\n'
        lines = parse_lines(raw, {'Verse 1': 2, 'Chorus': 2})
        self.assertEqual(lines['Verse 1'], ['First light', 'Last night'])
        self.assertEqual(lines['Chorus'], ['Hold on', 'Hold on'])

    def test_screen_controls(self):
        tree = ET.parse(ROOT / "Window.xaml")
        names = {element.get("Name") for element in tree.iter()}
        code = (ROOT / "ByteIdol.cs").read_text(encoding="utf8")
        for key in re.findall(r'(?:\bB|\bT|Get<\w+>)\("([A-Za-z]+)"\)', code):
            self.assertIn(key, names)
        for control in ("Example", "Preview", "Create", "Compare", "Winner",
                        "Extend", "Redo", "Play", "Wav", "Mp3"):
            self.assertIn('B("' + control + '").Click', code)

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
