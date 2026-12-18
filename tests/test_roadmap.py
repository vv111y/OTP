import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from roadmap import main, read_tasks

TABLE = """| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |"""
BASE = f"""# L · Lifecycle

Introductory prose.

## L1 · Recovery

{TABLE}
| L1.1 | done | - | [Record](../../PROJECT_STATE.md) | Replay the trace. |
| L1.2 | active | L1.1 | `step.py` | Check each step. |

## L2 · Clones

{TABLE}
| L2.1 | open | L1.1, B1.1 | `trace.py` | Show overlap. |
| L2.2 | open | L1.2, L2.1 | `fix.py` | Prevent overlap. |
| L2.3 | hold | - | `bench.py` | Measure waste. |
"""
OTHER = f"""# B · Capacity
## B1 · Budget
{TABLE}
| B1.1 | done | - | `capacity.py` | Verify counts. |
"""


class RoadmapTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.docs = Path(root.name)
        self.lifecycle = self.docs / 'lifecycle.md'
        self.lifecycle.write_text(BASE, encoding='utf-8')
        (self.docs / 'capacity.md').write_text(OTHER, encoding='utf-8')

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            main(args, self.docs)
        return out.getvalue()

    def test_default_ready_and_totals(self):
        summary = '2 projects, 3 milestones, 6 tasks, 1 ready, 2 done\n'
        self.assertEqual(self.run_cli('--check'), summary)
        self.assertEqual(self.run_cli(), self.run_cli('--ready'))
        self.assertEqual(self.run_cli().splitlines()[1:], ['L2.1  `trace.py`  Show overlap.'])

    def test_one_task(self):
        text = self.run_cli('L2.2')
        for fragment in ('Lifecycle', 'Clones', 'lifecycle.md:', '`fix.py`', 'Prevent overlap.',
                         'L1.2 (active)', 'L2.1 (open)', 'Blocked by  L1.2, L2.1'):
            self.assertIn(fragment, text)
        self.assertIn('L2.1 (ready)', self.run_cli('L2.1'))
        self.assertIn('B1.1 (done)', self.run_cli('L2.1'))

    def test_cli_errors(self):
        for args in [('L3.4',), ('--ready', 'L2.1'), ('--ready', '--check')]:
            with self.subTest(args=args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                self.run_cli(*args)
            self.assertEqual(err.exception.code, 2)

    def test_invalid_tables(self):
        for old, new in [('L1.2 | active', 'L1.1 | active'), ('## L2', '## L1'), ('## L2', '## B2'),
                         ('L2.3', 'L1.3'), ('L2.3', 'L2.03'), ('hold', 'paused'), ('B1.1', 'B1.9'),
                         ('L1.1, B1.1', 'L1.1, L1.1'), ('L1.1, B1.1', 'L1.1,'),
                         ('L1.1, B1.1', 'L2.2'), ('| open | L1.2', '| done | L1.2'),
                         ('| open | L1.2', '| active | L1.2'), ('| --- |', '| xx |'),
                         ('Task | State', 'ID | State'), ('Show overlap.', ''),
                         ('Show overlap.', 'Show | overlap.'), ('| L2.2', 'L2.2'),
                         ('| L2.2', '\n| L2.2')]:
            with self.subTest(change=(old, new)), self.assertRaises(ValueError):
                self.lifecycle.write_text(BASE.replace(old, new), encoding='utf-8')
                read_tasks(self.docs)

    def test_empty_and_duplicate_projects(self):
        (self.docs / 'duplicate.md').write_text(OTHER, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'duplicate project'):
            read_tasks(self.docs)
        with self.assertRaisesRegex(ValueError, 'empty'):
            read_tasks(self.docs / 'unused')
        self.lifecycle.write_text(f'# L · Title\n## L1 · Empty\n{TABLE}\n', encoding='utf-8')
        (self.docs / 'duplicate.md').unlink()
        with self.assertRaisesRegex(ValueError, 'missing'):
            read_tasks(self.docs)
