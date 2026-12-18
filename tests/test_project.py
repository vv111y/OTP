import re
import unittest
from pathlib import Path

from roadmap import PROJECTS, read_tasks

ROOT = PROJECTS.parents[1]


class ProjectTests(unittest.TestCase):
    def test_registry_and_index_agree(self):
        tasks = read_tasks()
        index = (ROOT / 'ROADMAP.md').read_text(encoding='utf-8')
        entries = re.findall(r'\]\((docs/projects/[^)]+\.md)\)', index)
        self.assertCountEqual(entries, [p.relative_to(ROOT).as_posix() for p in PROJECTS.glob('*.md')])
        for task in tasks.values():
            self.assertRegex(index, rf'\b{task.milestone.split()[0]}\b')
            if task.state == 'done':
                self.assertRegex(task.output, r'^\[.+\]\([^)]+\)$', task.key)

    def test_local_document_targets(self):
        files = [*ROOT.glob('*.md'), *(ROOT / 'docs').rglob('*.md'), *(ROOT / '.github').rglob('*.md')]
        for path in files:
            for url in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if url.startswith(('https://', 'http://', '#')):
                    continue
                with self.subTest(document=str(path.relative_to(ROOT)), link=url):
                    dest = (path.parent / url.split('#')[0]).resolve()
                    self.assertTrue(dest.is_relative_to(ROOT) and dest.exists())
