from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import review_heldout as rh  # noqa: E402

PASS = {'J': True, 'E': False}
FAIL = {'J': False, 'E': False}


def git(repo: Path, *args: str) -> str:
    env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}
    command = ['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *args]
    return subprocess.run(command, check=True, capture_output=True, text=True, env=env).stdout.strip()


class RegistrationTests(unittest.TestCase):
    def test_registration_passes_offline(self) -> None:
        self.assertEqual([], rh.check_registration())

    def test_changed_key_rubric_or_budget_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / 'study'
            shutil.copytree(rh.STUDY, study)
            key = study / 'keys' / 'ho-01.json'
            key.write_text(key.read_text().replace('database error', 'any error'))
            (study / 'rubric.md').write_text('changed\n')
            data = json.loads((study / 'study.json').read_text())
            data['budget_usd']['wave'] += 1
            data['execution_authorized'] = True
            (study / 'study.json').write_text(json.dumps(data))
            errors = rh.check_registration(study)
        for expected in ('key_sha256 drift', 'rubric.md changed', 'budget total', 'cannot authorize'):
            self.assertTrue(any(expected in error for error in errors), (expected, errors))


class BuildTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.clone = self.tmp / 'project'
        self.clone.mkdir()
        git(self.clone, 'init', '--quiet')
        (self.clone / 'app.py').write_text('def a():\n    return 1\n')
        (self.clone / 'store.py').write_text('def b():\n    return 2\n')
        os.symlink('app.py', self.clone / 'link.py')
        git(self.clone, 'add', '-A')
        git(self.clone, 'commit', '--quiet', '-m', 'base')
        base = git(self.clone, 'rev-parse', 'HEAD')
        (self.clone / 'app.py').write_text('def a():\n    return 10\n')
        (self.clone / 'store.py').write_text('def b():\n    return 20\n')
        (self.clone / 'uv.lock').write_text('generated\n')
        git(self.clone, 'add', '-A')
        git(self.clone, 'commit', '--quiet', '-m', 'head')
        self.case: dict[str, Any] = {
            'id': 'ho-test', 'base': base, 'head': git(self.clone, 'rev-parse', 'HEAD'),
            'exclude': ['uv.lock'], 'omitted_path': 'store.py',
        }
        self.study = self.tmp / 'study'
        (self.study / 'requirements').mkdir(parents=True)
        (self.study / 'requirements' / 'ho-test.md').write_text('# What the change should do\n')

    def build(self, variant: str) -> Path:
        out = self.tmp / variant
        rh.materialize(self.case, variant, self.clone, out, self.study)
        return out

    def test_the_pair_differs_only_by_the_omitted_file(self) -> None:
        complete, incomplete = self.build('complete'), self.build('incomplete')
        full, partial = (complete / 'CHANGE.diff').read_text(), (incomplete / 'CHANGE.diff').read_text()
        self.assertEqual(full.split('diff --git')[0], partial.split('diff --git')[0])
        self.assertIn('store.py | +1 -1', partial)
        self.assertIn('+    return 20', full)
        self.assertNotIn('+    return 20', partial)
        self.assertNotIn('+generated', full)
        self.assertTrue((complete / 'store.py').is_file())
        self.assertFalse((incomplete / 'store.py').exists())
        self.assertFalse((complete / '.git').exists())
        self.assertFalse((complete / 'link.py').is_symlink())
        self.assertEqual('app.py', (complete / 'link.py').read_text())

    def test_built_patch_reverses_to_the_base_file(self) -> None:
        out = self.build('complete')
        git(out, 'init', '--quiet')
        git(out, 'apply', '--reverse', 'CHANGE.diff')
        self.assertEqual('def a():\n    return 1\n', (out / 'app.py').read_text())

    def test_refuses_a_used_folder_or_a_changed_patch(self) -> None:
        self.build('complete')
        with self.assertRaisesRegex(ValueError, 'not empty'):
            self.build('complete')
        self.case['patch_sha256'] = {'incomplete': '0' * 64}
        with self.assertRaisesRegex(ValueError, 'differs from the registration'):
            self.build('incomplete')


class DecisionTests(unittest.TestCase):
    study = rh.load_study()

    def results(self, wins: int = 0, losses: int = 0, skill_errors: int = 0) -> dict[str, Any]:
        runs = []
        for number, case in enumerate(self.study['cases']):
            for variant in rh.variants(case):
                for arm in rh.COMPARISON:
                    for n in (1, 2, 3):
                        failing = (arm == rh.STRUCTURED and number < wins) or (
                            arm == rh.SKILL and wins <= number < wins + losses)
                        label = dict(FAIL if failing else PASS)
                        if arm == rh.SKILL and skill_errors:
                            label['E'] = True
                            skill_errors -= 1
                        runs.append({'case': case['id'], 'variant': variant, 'arm': arm, 'round': n,
                                     'final': [label, label], 'before': [label, label]})
        return {'runs': runs, 'disputed': []}

    def verdict(self, **kwargs: int) -> str:
        return str(rh.decide(self.study, self.results(**kwargs))['verdict'])

    def test_thresholds_for_twelve_cases(self) -> None:
        self.assertEqual([5, 7, 9, None], [rh.minimum_wins(losses, 12) for losses in range(4)])

    def test_adds_hurts_or_not_shown(self) -> None:
        self.assertEqual('not_shown', self.verdict())
        self.assertEqual('not_shown', self.verdict(wins=4))
        self.assertEqual('adds', self.verdict(wins=5))
        self.assertEqual('not_shown', self.verdict(wins=6, losses=1))
        self.assertEqual('adds', self.verdict(wins=7, losses=1))
        self.assertEqual('hurts', self.verdict(losses=5))

    def test_a_critical_error_blocks_adds(self) -> None:
        self.assertEqual('not_shown', self.verdict(wins=6, skill_errors=1))

    def test_one_grader_cannot_pass_a_run_and_fragility_is_reported(self) -> None:
        results = self.results(wins=5)
        for run in results['runs']:
            if run['arm'] == rh.STRUCTURED:
                run['before'] = [PASS, run['before'][1]]
        outcome = rh.decide(self.study, results)
        self.assertEqual('adds', outcome['verdict'])
        self.assertEqual('not_shown', outcome['single_grader_verdicts']['first_grader'])
        self.assertTrue(outcome['fragile'])
        for run in results['runs']:
            run['final'] = [PASS, FAIL] if run['arm'] == rh.SKILL else run['final']
        self.assertNotEqual('adds', rh.decide(self.study, results)['verdict'])

    def test_missing_runs_or_too_many_disputes_give_no_decision(self) -> None:
        results = self.results(wins=12)
        results['runs'].pop()
        self.assertEqual('no_decision', rh.decide(self.study, results)['verdict'])
        results = self.results(wins=12)
        results['disputed'] = ['ho-01', 'ho-02', 'ho-03']
        self.assertEqual('no_decision', rh.decide(self.study, results)['verdict'])


if __name__ == '__main__':
    unittest.main()
