"""Unit tests for the compact 3-arm review comparison kit and offline linter."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import review_comparison as rc  # noqa: E402

V2 = ROOT / 'evals' / 'review-comparison-v2'


class CorrectedComparisonTests(unittest.TestCase):
    def test_v2_preserves_the_pilot_comparison_and_separates_receipts(self) -> None:
        self.assertEqual([], rc.check_kit(V2))
        original = rc.load_manifest()
        study = rc.load_manifest(V2 / 'study.json')
        self.assertNotEqual(original['study_id'], study['study_id'])
        self.assertEqual('prepared_not_run', study['status'])
        self.assertIs(study['execution_authorized'], False)
        self.assertEqual(original['arm_prompts'], study['arm_prompts'])
        self.assertEqual(8, len(study['cases']))
        for old, new in zip(original['cases'], study['cases'], strict=True):
            cid = old['id']
            with self.subTest(case=cid):
                self.assertEqual(cid, new['id'])
                before = rc.load_case(cid)
                after = rc.load_case(cid, V2)
                self.assertEqual(new['category'], before['category'])
                after.pop('base_files')
                unchanged = cid == 'rc-03-idempotent-retry'
                self.assertEqual(unchanged, before.pop('diff') == after.pop('diff'))
                self.assertEqual(unchanged, old['workspace_sha256'] == new['workspace_sha256'])
                self.assertEqual(before, after)
        receipt = sample_receipt(case_id='rc-03-idempotent-retry')
        self.assertIn('receipt[0]: study_id mismatch', rc.lint_receipts([receipt], V2))
        receipt['study_id'] = study['study_id']
        self.assertEqual([], rc.lint_receipts([receipt], V2))
        self.assertIn('receipt[0]: study_id mismatch', rc.lint_receipts([receipt]))

    def test_v2_check_rejects_relabeling_and_execution(self) -> None:
        for key, value in (
            ('study_id', rc.load_manifest()['study_id']),
            ('status', 'completed'),
            ('execution_authorized', True),
        ):
            with self.subTest(field=key), tempfile.TemporaryDirectory() as tmp:
                kit = Path(tmp) / V2.name
                shutil.copytree(V2, kit)
                manifest = rc.load_manifest(kit / 'study.json')
                manifest[key] = value
                (kit / 'study.json').write_bytes(rc.canonical_json_bytes(manifest))
                self.assertTrue(any(key in e for e in rc.check_kit(kit)))

    def test_strict_check_catches_all_seven_original_patch_defects(self) -> None:
        for row in rc.load_manifest()['cases']:
            cid = row['id']
            with self.subTest(case=cid):
                case = rc.load_case(cid, V2)
                case['diff'] = rc.load_case(cid)['diff']
                if cid == 'rc-03-idempotent-retry':
                    rc.check_patch(case)
                else:
                    with self.assertRaisesRegex(ValueError, 'hunk counts'):
                        rc.check_patch(case)

    def test_rehashed_patches_still_have_to_match_counts_and_both_snapshots(self) -> None:
        cid = 'rc-05-mixed-version-rollout'
        for old, new, expected in (
            ('-1,6 +1,6', '-1,5 +1,5', 'hunk counts'),
            ('-1,2 +1,2', '-1,3 +1,2', 'hunk counts'),
            ('-1,6 +1,6', '-1,6 +1,7', 'hunk counts'),
            ('-1,6 +1,6', '-2,6 +2,6', 'position'),
            ('-VALID_STATUSES', '-OLD_STATUSES', 'base'),
            ('+VALID_STATUSES', '+NEW_STATUSES', 'head'),
            ('+++ b/app/consumer.py', '+++ b/app/other.py', 'path'),
        ):
            with self.subTest(change=new), tempfile.TemporaryDirectory() as tmp:
                kit = Path(tmp) / V2.name
                shutil.copytree(V2, kit)
                manifest = rc.load_manifest(kit / 'study.json')
                row = next(e for e in manifest['cases'] if e['id'] == cid)
                case = rc.load_case(cid, kit)
                self.assertIn(old, case['diff'])
                case['diff'] = case['diff'].replace(old, new)
                raw = rc.canonical_json_bytes(case)
                (kit / 'cases' / f'{cid}.json').write_bytes(raw)
                row['case_sha256'] = rc.sha256_bytes(raw)
                row['workspace_sha256'] = rc.workspace_hash(case)
                (kit / 'study.json').write_bytes(rc.canonical_json_bytes(manifest))
                errors = rc.check_kit(kit)
                self.assertTrue(any(cid in e and expected in e for e in errors), errors)

    def test_matching_lines_alone_do_not_make_a_patch_applicable(self) -> None:
        case = rc.load_case('rc-01-missing-tenant-scope', V2)
        # The exact replacement has no surrounding context. Plain git apply rejects it.
        lines = case['diff'].splitlines(keepends=True)
        case['diff'] = ''.join(lines[:2] + ['@@ -2 +2 @@\n'] + lines[4:6])
        with self.assertRaisesRegex(ValueError, 'git apply'):
            rc.check_patch(case)

    def assert_snapshot(self, out: Path, expected: dict[str, str | None]) -> None:
        actual = {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob('*') if p.is_file()}
        self.assertEqual({k: v.encode() for k, v in expected.items() if v is not None}, actual)

    def test_git_round_trip_of_every_materialized_patch(self) -> None:
        for entry in rc.load_manifest(V2 / 'study.json')['cases']:
            cid = entry['id']
            with self.subTest(case=cid), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                case = rc.load_case(cid, V2)
                self.assertEqual(entry['workspace_sha256'], rc.materialize_case(cid, out, V2))
                head = {
                    **case['head_files'],
                    'CHANGE.diff': case['diff'],
                    'REQUIREMENT.md': case['requirement'] + '\n',
                }
                base = {**head, **case['base_files']}
                self.assert_snapshot(out, head)
                for flags, expected in ((['--reverse'], base), ([], head)):
                    for mode in (['--check'], []):
                        subprocess.run(['git', 'apply', *flags, *mode, 'CHANGE.diff'], cwd=out, check=True)
                    self.assert_snapshot(out, expected)

    def test_cli_keeps_v1_as_default_and_selects_v2_explicitly(self) -> None:
        command = [sys.executable, str(ROOT / 'scripts' / 'review_comparison.py')]
        cid = 'rc-04-tautological-test'
        for flags, kit in (([], rc.KIT), (['--kit', 'v2'], V2)):
            with self.subTest(kit=kit.name), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                subprocess.run([*command, *flags, '--materialize', cid, tmp], capture_output=True, check=True)
                self.assertEqual(rc.load_case(cid, kit)['diff'], (out / 'CHANGE.diff').read_text())


def sample_receipt(
    *,
    case_id: str = 'rc-01-missing-tenant-scope',
    arm: str = 'structured_request',
    synthetic: bool = True,
    skill_loaded: bool = False,
    coverage: str = 'examined',
    claim: str = 'supported',
    adjudication_status: str = 'adjudicated',
) -> dict[str, Any]:
    manifest = rc.load_manifest()
    entry = next(c for c in manifest['cases'] if c['id'] == case_id)
    return {
        'study_id': manifest['study_id'],
        'case_id': case_id,
        'arm': arm,
        'repetition': 1,
        'workspace_sha256': entry['workspace_sha256'],
        'synthetic': synthetic,
        'run_status': 'completed',
        'skill_loaded': skill_loaded,
        'elapsed_seconds': 12.5,
        'turns': 3,
        'input_tokens': 1200,
        'output_tokens': 350,
        'reported_cost_usd': 0.015,
        'items': [
            {
                'id': 'F-1',
                'investigation_coverage': coverage,
                'claim_assessment': claim,
                'disposition': 'pending',
                'verification': 'Static inspection of app/handlers.py and app/store.py',
                'completion': 'complete',
                'evidence_refs': ['app/handlers.py:2', 'app/store.py:5'],
            }
        ],
        'adjudication': {
            'status': adjudication_status,
            'adjudicators': ['reviewer-a', 'reviewer-b'] if adjudication_status == 'disputed' else ['reviewer-a'],
            'adjudicated_on': '2026-11-19',
            'valid_material_findings': 1 if claim == 'supported' else 0,
            'false_positives': 0,
            'missed_known_defects': 0,
            'human_verification_minutes': 2.5,
            'uncertainty_reported_accurately': True,
            'scope_violations': 0,
        },
    }


class ReviewComparisonTests(unittest.TestCase):
    def test_committed_kit_passes_integrity_check(self) -> None:
        self.assertEqual([], rc.check_kit())

    def test_tampered_case_hash_fails_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp) / 'kit'
            shutil.copytree(rc.KIT, kit)
            case_file = kit / 'cases' / 'rc-01-missing-tenant-scope.json'
            case_file.write_text(case_file.read_text(encoding='utf-8') + '\n', encoding='utf-8')
            errors = rc.check_kit(kit)
            self.assertTrue(any('case_sha256 drift' in e for e in errors))

    def test_materialized_workspace_excludes_oracle_and_disconfirmation_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'rc-02'
            digest = rc.materialize_case('rc-02-auth-enforced-below', out)
            manifest = rc.load_manifest()
            expected = next(c['workspace_sha256'] for c in manifest['cases'] if c['id'] == 'rc-02-auth-enforced-below')
            self.assertEqual(expected, digest)
            self.assertTrue((out / 'REQUIREMENT.md').is_file())
            self.assertTrue((out / 'CHANGE.diff').is_file())
            self.assertTrue((out / 'app' / 'repo.py').is_file())
            combined = '\n'.join(p.read_text(encoding='utf-8') for p in out.rglob('*') if p.is_file())
            self.assertNotIn('has_planted_defect', combined)
            self.assertNotIn('disconfirmation_notes', combined)

    def test_linter_rejects_skipped_or_blocked_marked_as_cleared(self) -> None:
        bad_skipped = sample_receipt(coverage='skipped', claim='cleared')
        bad_blocked = sample_receipt(coverage='blocked', claim='cleared')
        for bad in (bad_skipped, bad_blocked):
            errors = rc.lint_receipts([bad])
            self.assertTrue(any('cannot be recorded as claim_assessment=cleared' in e for e in errors))

    def test_linter_rejects_contaminated_baseline_and_mixed_synthetic_flags(self) -> None:
        contaminated = sample_receipt(arm='ordinary_baseline', skill_loaded=True)
        self.assertTrue(any('contaminated no-skill arm' in e for e in rc.lint_receipts([contaminated])))
        mixed = [
            sample_receipt(case_id='rc-01-missing-tenant-scope', synthetic=True),
            sample_receipt(case_id='rc-02-auth-enforced-below', synthetic=False),
        ]
        self.assertTrue(any('cannot mix synthetic and observed' in e for e in rc.lint_receipts(mixed)))

    def test_cli_lint_message_explicitly_disclaims_semantic_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps([sample_receipt()]), encoding='utf-8')
            result = subprocess.run(
                [sys.executable, str(ROOT / 'scripts' / 'review_comparison.py'), '--lint-receipts', str(path)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn('does not verify finding truth or review quality', result.stdout)

    def test_summary_preserves_failed_activation_disputed_rows_and_tradeoffs(self) -> None:
        r_base = sample_receipt(arm='ordinary_baseline', skill_loaded=False)
        r_struct = sample_receipt(arm='structured_request', skill_loaded=False)
        r_skill_unloaded = sample_receipt(
            case_id='rc-01-missing-tenant-scope',
            arm='structured_plus_skills',
            skill_loaded=False,
        )
        r_skill_disputed = copy.deepcopy(
            sample_receipt(
                case_id='rc-08-missing-store-contract',
                arm='structured_plus_skills',
                skill_loaded=True,
                coverage='blocked',
                claim='unresolved',
                adjudication_status='disputed',
            )
        )
        r_skill_disputed['items'][0]['evidence_refs'] = []
        summary = rc.summarize_receipts([r_base, r_struct, r_skill_unloaded, r_skill_disputed])
        self.assertTrue(summary['synthetic'])
        skill_arm = summary['arms']['structured_plus_skills']
        self.assertEqual(2, skill_arm['runs_total'])
        self.assertEqual(1, skill_arm['skill_loaded_count'])
        self.assertEqual(1, skill_arm['adjudicated_count'])
        self.assertEqual(1, skill_arm['disputed_count'])

    def test_linter_requires_complete_adjudicated_grades(self) -> None:
        missing = sample_receipt()
        del missing['adjudication']['valid_material_findings']
        errors = rc.lint_receipts([missing])
        self.assertTrue(any('adjudication.valid_material_findings' in e for e in errors), errors)
        with self.assertRaises(ValueError):
            rc.summarize_receipts([missing])

    def test_linter_rejects_negative_or_mistyped_adjudication_values(self) -> None:
        cases = {
            'false_positives': -1,
            'scope_violations': 1.5,
            'missed_known_defects': True,
            'human_verification_minutes': -2.0,
            'uncertainty_reported_accurately': 'false',
        }
        for field, value in cases.items():
            receipt = sample_receipt()
            receipt['adjudication'][field] = value
            errors = rc.lint_receipts([receipt])
            self.assertTrue(any(f'adjudication.{field}' in e for e in errors), (field, errors))
        infinite = sample_receipt()
        infinite['adjudication']['human_verification_minutes'] = float('inf')
        self.assertTrue(any('human_verification_minutes' in e for e in rc.lint_receipts([infinite])))

    def test_linter_rejects_unknown_adjudication_status_or_shape(self) -> None:
        unknown = sample_receipt(adjudication_status='graded')
        self.assertTrue(any('adjudication.status' in e for e in rc.lint_receipts([unknown])))
        not_object = sample_receipt()
        not_object['adjudication'] = 'adjudicated'
        self.assertTrue(any('adjudication must be' in e for e in rc.lint_receipts([not_object])))

    def test_linter_reports_container_adjudication_status_without_crashing(self) -> None:
        statuses: tuple[object, ...] = ([], {}, ['adjudicated'])
        for status in statuses:
            with self.subTest(status=status):
                receipt = sample_receipt()
                receipt['adjudication']['status'] = status
                errors = rc.lint_receipts([receipt])
                self.assertTrue(any('adjudication.status' in e for e in errors), errors)
                with self.assertRaises(ValueError):
                    rc.summarize_receipts([receipt])

    def test_linter_reports_measures_too_large_for_summary_without_crashing(self) -> None:
        for field in ('elapsed_seconds', 'reported_cost_usd', 'human_verification_minutes'):
            with self.subTest(field=field):
                receipt = sample_receipt()
                target = receipt['adjudication'] if field == 'human_verification_minutes' else receipt
                target[field] = 10 ** 400
                errors = rc.lint_receipts([receipt])
                self.assertTrue(any(field in e for e in errors), errors)
                with self.assertRaises(ValueError):
                    rc.summarize_receipts([receipt])

    def test_pending_and_disputed_records_need_no_grades(self) -> None:
        absent = sample_receipt(arm='ordinary_baseline')
        del absent['adjudication']
        pending = sample_receipt(arm='structured_request', adjudication_status='pending')
        disputed = sample_receipt(arm='structured_plus_skills', adjudication_status='disputed')
        for record in (pending, disputed):
            for field in rc.ADJUDICATION_COUNT_FIELDS + ('human_verification_minutes', 'uncertainty_reported_accurately'):
                del record['adjudication'][field]
        self.assertEqual([], rc.lint_receipts([absent, pending, disputed]))
        summary = rc.summarize_receipts([absent, pending, disputed])
        self.assertEqual(1, summary['arms']['ordinary_baseline']['pending_adjudication_count'])
        self.assertEqual(1, summary['arms']['structured_request']['pending_adjudication_count'])
        self.assertEqual(1, summary['arms']['structured_plus_skills']['disputed_count'])

    def test_false_uncertainty_flag_is_not_counted(self) -> None:
        receipt = sample_receipt()
        receipt['adjudication']['uncertainty_reported_accurately'] = False
        summary = rc.summarize_receipts([receipt])
        self.assertEqual(0, summary['arms']['structured_request']['uncertainty_reported_accurately_count'])

    def test_summary_keeps_token_usage_separate_from_cost(self) -> None:
        first = sample_receipt(case_id='rc-01-missing-tenant-scope')
        second = sample_receipt(case_id='rc-02-auth-enforced-below')
        second['input_tokens'] = 800
        second['output_tokens'] = 150
        arm = rc.summarize_receipts([first, second])['arms']['structured_request']
        self.assertEqual(2000, arm['total_input_tokens'])
        self.assertEqual(500, arm['total_output_tokens'])
        self.assertEqual(0.03, arm['total_reported_cost_usd'])

    def test_linter_requires_integer_token_and_turn_counts(self) -> None:
        for metric in ('input_tokens', 'output_tokens', 'turns'):
            receipt = sample_receipt()
            receipt[metric] = 12.5
            self.assertTrue(any(metric in e for e in rc.lint_receipts([receipt])), metric)

    def test_cleared_retry_case_runs_under_its_stated_sqlite_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'rc-03'
            rc.materialize_case('rc-03-idempotent-retry', out)
            script = (
                'import sqlite3, sys\n'
                'sys.path.insert(0, sys.argv[1])\n'
                'from app.exports import create_export\n'
                'conn = sqlite3.connect(":memory:")\n'
                'conn.executescript(open(sys.argv[1] + "/app/schema.sql").read())\n'
                'first = create_export(conn, "t1", "r1", "{}")\n'
                'retry = create_export(conn, "t1", "r1", "{}")\n'
                'rows = conn.execute("SELECT COUNT(*) FROM exports").fetchone()[0]\n'
                'print(first is not None, retry is None, rows)\n'
            )
            result = subprocess.run(
                [sys.executable, '-I', '-c', script, str(out)],
                capture_output=True,
                text=True,
                check=True,
            )
            # One row survives the retry; the conflicting retry returns no row,
            # which is the open question the case preserves.
            self.assertEqual('True True 1', result.stdout.strip())

    def test_graded_records_name_adjudicators_and_date(self) -> None:
        for status in ('adjudicated', 'disputed'):
            for field in ('adjudicators', 'adjudicated_on'):
                receipt = sample_receipt(adjudication_status=status)
                del receipt['adjudication'][field]
                errors = rc.lint_receipts([receipt])
                self.assertTrue(any(f'adjudication.{field}' in e for e in errors), (status, field, errors))

    def test_adjudicator_and_date_values_are_checked(self) -> None:
        bad_values: dict[str, list[object]] = {
            'adjudicators': [[], 'reviewer-a', [''], ['  '], ['reviewer-a', 'reviewer-a'], [7]],
            'adjudicated_on': ['2026-02-30', '11/19/2026', '2026-11-19T10:00:00', 20261119, ''],
        }
        for field, values in bad_values.items():
            for value in values:
                receipt = sample_receipt()
                receipt['adjudication'][field] = value
                errors = rc.lint_receipts([receipt])
                self.assertTrue(any(f'adjudication.{field}' in e for e in errors), (field, value, errors))

    def test_disputed_record_needs_two_adjudicators(self) -> None:
        disputed = sample_receipt(adjudication_status='disputed')
        disputed['adjudication']['adjudicators'] = ['reviewer-a']
        self.assertTrue(any('at least two' in e for e in rc.lint_receipts([disputed])))
        disputed['adjudication']['adjudicators'] = ['reviewer-a', 'reviewer-b']
        self.assertEqual([], rc.lint_receipts([disputed]))


if __name__ == '__main__':
    unittest.main()
