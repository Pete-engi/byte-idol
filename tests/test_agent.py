import json
from pathlib import Path
import subprocess
import sys
import unittest

root = Path(__file__).resolve().parents[1]


class AgentTests(unittest.TestCase):
    def test_skills_agree(self):
        skills = [(root / folder / 'skills/byte-idol/SKILL.md').read_text(encoding='utf8')
                  for folder in ('.agents', '.claude')]
        self.assertEqual(*skills)

    def test_plan(self):
        result = subprocess.check_output([sys.executable, str(root / 'byte_idol.py'),
                                          'Country in G major, 98 BPM', '--plan',
                                          '--versions', '2', '--voice', 'Reed'])
        job = json.loads(result)
        self.assertEqual((job['singer'], job['takes'], job['bpm']), ('Reed - Country', 2, 98))

    def test_reject_invalid_request(self):
        result = subprocess.run([sys.executable, str(root / 'byte_idol.py'), 'rock',
                                 '--plan', '--versions', '4'], capture_output=True)
        self.assertEqual(result.returncode, 2)
