"""Scope and evidence bindings for the proposed originality decision."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import update_delta_ledger  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKET = 'docs/audits/originality-approval-2026-10-20.json'
DELTA = 'docs/audits/post-acceptance-delta-2026-10-20.json'
CURRENT_DELTA = 'docs/audits/delta-ledger-after-0.19.0.json'
RELEASE = '33abe1bcfcb6e66e0cc00e14b2d7744b6d76a052'


def git(*args: str) -> bytes:
    return subprocess.check_output(['git', *args], cwd=ROOT)


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def inventory_digest(value: object) -> str:
    return digest((json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode())


class NoncanonicalDispositionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.audit: dict[str, Any] = json.loads((ROOT / PACKET).read_text())

    def test_current_ci_action_pins_match_reviewed_provenance(self) -> None:
        observed: dict[str, set[str]] = {}
        for path in sorted((ROOT / '.github/workflows').iterdir()):
            if path.suffix not in {'.yml', '.yaml'}:
                continue
            workflow = yaml.safe_load(path.read_text())
            for job in workflow['jobs'].values():
                for entry in [job, *job.get('steps', [])]:
                    use = entry.get('uses')
                    if not isinstance(use, str) or use.startswith('./'):
                        continue
                    name, separator, revision = use.partition('@')
                    self.assertEqual('@', separator, str(path))
                    observed.setdefault(name, set()).add(revision)
        actions = json.loads((ROOT / 'provenance/ci-actions.json').read_text())['actions']
        expected = {record['name']: {record['pinned_revision']} for record in actions}
        self.assertEqual(expected, observed)

    def test_full_input_and_corrected_payload_are_accounted_for(self) -> None:
        audit = self.audit
        source = audit['reviewed_source']
        git('merge-base', '--is-ancestor', source, 'HEAD')
        paths = git('ls-tree', '-r', '--name-only', source).decode().splitlines()
        self.assertEqual(set(paths), set(audit['inventory']))
        for path in paths:
            self.assertEqual(digest(git('show', source + ':' + path)), audit['inventory'][path], path)
        self.assertEqual(inventory_digest(audit['inventory']), audit['inventory_sha256'])
        result = dict(audit['inventory'])
        for path in audit['payload_exclusions']:
            result.pop(path, None)
        result.update(audit['corrections'])
        result.update(audit['new_payload_files'])
        self.assertEqual(inventory_digest(result), audit['result_inventory_sha256'])
        accepted = json.loads((ROOT / 'docs/audits/originality-acceptance-0.18.0.json').read_text())
        revision = accepted['accepted_revision']
        git('merge-base', '--is-ancestor', revision, 'HEAD')
        for path, expected in result.items():
            self.assertEqual(digest(git('show', revision + ':' + path)), expected, path)
        # One ledger per release: the accepted-payload ledger closed at the v0.19.0 tag.
        delta = json.loads((ROOT / DELTA).read_text())
        self.assertEqual((ROOT / DELTA).read_bytes(), git('show', RELEASE + ':' + DELTA))
        self.assertEqual(revision, delta['accepted_revision'])
        self.assertEqual('scoped_technical_delta_review', delta['status'])
        self.assertFalse(delta['new_maintainer_acceptance'])
        self.assertTrue(delta['review_method'])
        expected_current = dict(result)
        for path, record in delta['changes'].items():
            self.assertEqual(result.get(path), record['before_sha256'], path)
            self.assertTrue(record['expression_and_license_review'], path)
            expected_current[path] = record['after_sha256']
        release_digests = update_delta_ledger.tree_digests(ROOT, RELEASE)
        released = set(release_digests)
        for path, expected in expected_current.items():
            if expected is None:
                self.assertNotIn(path, released, path)
            else:
                self.assertEqual(release_digests.get(path), expected, path)
        self.assertEqual(set(paths) - {p for p in paths if p.startswith('skills/')}, set(audit['noncanonical_classes']))
        # The new manifest is a separately validated envelope, not part of its own source hash.
        self.assertEqual(['releases/0.19.0/manifest.json'], delta['additional_payload_exclusions'])
        known = set(expected_current) | set(audit['payload_exclusions']) | {DELTA, 'releases/0.19.0/manifest.json'}
        # Accepted decisions are separate envelopes, never retroactive edits to this proposal.
        self.assertFalse(released - known, sorted(released - known))
        # Changes after the release are accounted for by the current per-release ledger.
        current = json.loads((ROOT / CURRENT_DELTA).read_text())
        self.assertEqual(RELEASE, current['release_baseline']['revision'])
        self.assertEqual(DELTA, current['release_baseline']['closed_ledger'])
        self.assertEqual([], update_delta_ledger.check_ledger(ROOT))
        for record in audit['source_families']:
            git('merge-base', '--is-ancestor', record['creation_revision'], source)
            license_bytes = git('show', record['creation_revision'] + ':LICENSE')
            self.assertEqual(digest(license_bytes), record['license_sha256'])

    def test_icon_dependency_and_preserved_record_evidence_is_bound(self) -> None:
        audit = self.audit
        icon = audit['artwork']
        payload = (ROOT / icon['path']).read_bytes()
        self.assertEqual(digest(payload), icon['sha256'])
        self.assertEqual(payload, git('show', icon['creation_revision'] + ':' + icon['path']))
        self.assertEqual(11, len(icon['generated_copies']))
        for path in icon['generated_copies']:
            self.assertEqual(payload, git('show', 'cd9ff2417a5b6ca468642fad2da179dbebd99cbd:' + path))
        self.assertEqual('not_executed_infrastructure_approval_failure', icon['retained_events'][0]['result'])
        self.assertTrue(any(r['result'] == 'retained_tool_reports_completion' for r in icon['retained_events']))
        for source, record in audit['preserved_packets'].items():
            self.assertEqual(digest((ROOT / source).read_bytes()), record)
        tools = json.loads((ROOT / 'provenance/ci-tools.json').read_text())['tools']
        receipts = {r['name']: r for r in audit['ci_dependencies']}
        self.assertEqual({r['name'] for r in tools}, set(receipts))
        for tool in tools:
            receipt = receipts[tool['name']]
            self.assertEqual(tool['version'], receipt['version'])
            self.assertEqual([tool['artifact_sha256']], [r['sha256'] for r in receipt['matched_artifacts']])
            self.assertFalse(receipt['bundled'])
        accepted = json.loads((ROOT / 'docs/audits/originality-acceptance-0.18.0.json').read_text())
        actions = json.loads(git('show', accepted['accepted_revision'] + ':provenance/ci-actions.json'))['actions']
        action_receipts = {r['name']: r for r in audit['license_file_receipts']}
        for action in actions:
            self.assertEqual(action['pinned_revision'], action_receipts[action['name']]['pinned_revision'])
            self.assertEqual('MIT', action_receipts[action['name']]['license'])
        self.assertEqual('bounded_technical_review', audit['review_depth']['claim'])
        self.assertFalse(audit['review_depth']['every_line_independently_compared'])

    def test_proposed_policy_decision_is_explicit_and_unaccepted(self) -> None:
        audit = self.audit
        self.assertEqual('proposed', audit['status'])
        self.assertEqual('pending', audit['maintainer_decision']['status'])
        self.assertIsNone(audit['maintainer_decision']['accepted_by'])
        self.assertIsNone(audit['maintainer_decision']['accepted_revision'])
        self.assertEqual('requires_explicit_maintainer_approval', audit['policy_replacement']['status'])
        self.assertEqual('retain_until_accepted', audit['originality_hold'])
        self.assertTrue(audit['decision_text'])
        gaps = {r['id']: r for r in audit['remaining_gaps']}
        self.assertEqual('not_established', gaps['exclusive-human-contribution']['status'])
        self.assertEqual('not_performed', gaps['outside-corpus-comparison']['status'])
        self.assertEqual('not_observed', gaps['independent-human-review']['status'])
        self.assertTrue(all(r['proposed_disposition'] for r in gaps.values()))
        self.assertIn('release', audit['excluded_authorizations'])
        self.assertIn('paid evaluations', audit['excluded_authorizations'])
        self.assertNotIn('acceptance', audit['implementation_actions'])
