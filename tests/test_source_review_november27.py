"""Bind both November 27 pin transitions to their individual source reviews."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PR106_BASE = '6b6022ce53cedbba1614e96c44a9db8e8cb1ecfd'
# Where the PR 106 ledger's pins and reviews ended up. Later re-reviews move the
# live files, so the historical checks read this revision instead.
PR106_REVIEWED = 'c5d1429e675eaced9dc0dc380a0a270753892ce0'


def _at(revision: str, path: str) -> bytes:
    return subprocess.check_output(['git', 'show', revision + ':' + path], cwd=ROOT)


class NovemberSourceCloseoutTests(unittest.TestCase):
    def test_each_changed_pin_has_a_review_and_repeated_capture(self) -> None:
        ledger = json.loads((ROOT / 'docs/audits/source-review-2026-11-27.json').read_text())
        baseline = subprocess.check_output(
            ['git', 'show', ledger['reviewed_revision'] + ':catalog/upstream-pins.json'], cwd=ROOT)
        self.assertEqual(hashlib.sha256(baseline).hexdigest(), ledger['pins_before_sha256'])
        original = json.loads(baseline)
        expected = {r['source_url']: r for r in original['sources']}
        reports = {}
        for name in ('initial_report', 'intermediate_report', 'final_report'):
            raw = (ROOT / ledger[name]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), ledger[name + '_sha256'])
            reports[name] = json.loads(raw)
        initial = reports['initial_report']['records']
        changed = {r['source_url'] for r in initial if r['result'] == 'changed'}
        self.assertEqual(47, len(changed))
        self.assertEqual(47, len(ledger['records']))
        self.assertEqual(changed, {r['source_url'] for r in ledger['records']})
        late = [r for r in reports['intermediate_report']['records'] if r['result'] != 'pass']
        self.assertEqual(['https://genai.owasp.org/wp-json/wp/v2/pages/50812'], [r['source_url'] for r in late])
        reviews = json.loads(_at(PR106_BASE, 'catalog/upstream-reviews.json'))['reviews']
        affected = {r['url']: r['affected_skills'] for r in reviews}
        for record in ledger['records']:
            old, new = record['before_pin'], record['after_pin']
            self.assertEqual(expected.pop(record['source_url']), old)
            self.assertEqual(record['affected_skills'], affected[new['source_url']])
            self.assertTrue(record['finding'])
            self.assertGreaterEqual(len(record['observations']), 2)
            for obs in record['observations']:
                self.assertEqual((new['marker_kind'], new['marker_value']), (obs['marker_kind'], obs['marker_value']))
            expected[new['source_url']] = new
        current_bytes = subprocess.check_output(
            ['git', 'show', PR106_BASE + ':catalog/upstream-pins.json'], cwd=ROOT)
        self.assertEqual(hashlib.sha256(current_bytes).hexdigest(), ledger['pins_after_sha256'])
        current = json.loads(current_bytes)
        self.assertEqual(original['reviewed_on'], current['reviewed_on'])
        self.assertEqual(original['max_review_age_days'], current['max_review_age_days'])
        self.assertEqual(expected, {r['source_url']: r for r in current['sources']})
        final = reports['final_report']
        self.assertEqual('pass', final['result'])
        self.assertEqual(69, len(final['records']))
        self.assertEqual(set(expected), {r['source_url'] for r in final['records']})
        for observation in final['records']:
            pin = expected[observation['source_url']]
            marker = pin['marker_kind'] + ':' + pin['marker_value']
            self.assertEqual((marker, marker, 'pass'),
                             (observation['expected_marker'], observation['observed_marker'], observation['result']))

    def test_pr106_repins_only_the_reviewed_markers(self) -> None:
        ledger = json.loads((ROOT / 'docs/audits/source-review-pr106-2026-11-27.json').read_bytes())
        self.assertEqual(PR106_BASE, ledger['reviewed_revision'])
        baseline = subprocess.check_output(['git', 'show', PR106_BASE + ':catalog/upstream-pins.json'], cwd=ROOT)
        self.assertEqual(hashlib.sha256(baseline).hexdigest(), ledger['pins_before_sha256'])
        expected = json.loads(baseline)
        pins = {r['source_url']: r for r in expected['sources']}
        reviews = {r['url']: r for r in json.loads(_at(PR106_REVIEWED, 'catalog/upstream-reviews.json'))['reviews']}
        records = ledger['records']
        self.assertEqual(5, len(records))
        self.assertEqual(5, len({r['source_url'] for r in records}))
        kind_changes = {'https://docs.swift.org/latest/documentation/': 'content-sha256',
                        'https://opentelemetry.io/docs/concepts/signals/': 'normalized-content-sha256'}
        for row in records:
            url = row['source_url']
            pin = pins[url]
            self.assertEqual(pin['marker_kind'], row.get('previous_kind', row['marker_kind']))
            self.assertEqual(pin['marker_value'], row['previous_value'])
            self.assertEqual(kind_changes.get(url, pin['marker_kind']), row['marker_kind'])
            self.assertNotEqual(row['previous_value'], row['reviewed_value'])
            self.assertEqual(row['affected_skills'], reviews[url]['affected_skills'])
            self.assertIn(row['finding'], reviews[url]['finding'])
            observations = row['observations']
            self.assertGreaterEqual(len({o['observed_at'] for o in observations}), 2)
            for observation in observations:
                self.assertEqual((row['marker_kind'], row['reviewed_value']),
                                 (observation['marker_kind'], observation['marker_value']))
            pin.update(marker_kind=row['marker_kind'], marker_value=row['reviewed_value'])
        reviewed = _at(PR106_REVIEWED, 'catalog/upstream-pins.json')
        self.assertEqual(expected, json.loads(reviewed))
        self.assertEqual(hashlib.sha256(reviewed).hexdigest(), ledger['pins_after_sha256'])
