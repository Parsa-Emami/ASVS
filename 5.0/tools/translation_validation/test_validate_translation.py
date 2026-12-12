"""CLI regression checks for ASVS translation validation."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent


class TranslationCLI(unittest.TestCase):
    def run_validator(self, source=None, translated=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / '5.0'
            original = root / 'en'
            original.mkdir(parents=True)
            target = root / 'fa'
            target.mkdir()
            # A non-Markdown file is not an ASVS source chapter.
            (original / 'README.txt').write_text('not a source chapter', encoding='utf-8')
            if source is not None:
                (original / 'chapter.md').write_text(source, encoding='utf-8')
            if translated is not None:
                (target / 'chapter.md').write_text(translated, encoding='utf-8')
            tools = root / 'tools' / 'translation_validation'
            shutil.copytree(TOOL_DIR, tools, ignore=shutil.ignore_patterns('__pycache__'))
            return subprocess.run(
                [sys.executable, str(tools / 'validate_translation.py'), '--translated-folder', 'fa'],
                capture_output=True, text=True, encoding='utf-8', timeout=20, check=False,
            )

    def test_existing_source_directory_without_markdown_does_not_pass(self):
        result = self.run_validator()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('No original Markdown files found:', result.stdout)
        self.assertNotIn('Overall: PASS', result.stdout)

    def test_nonempty_matching_chapter_passes(self):
        result = self.run_validator('# Chapter\n\nText.\n', '# فصل\n\nمتن.\n')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Total files: 1', result.stdout)
        self.assertIn('Overall: PASS', result.stdout)

    def test_nonempty_source_with_missing_translation_still_fails(self):
        result = self.run_validator('# Chapter\n')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('Missing translation for chapter.md', result.stdout)
