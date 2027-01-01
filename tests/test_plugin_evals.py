from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from cataloglib import read_skill_metadata  # noqa: E402
import export_plugin_evals as exporter  # noqa: E402
import visual_review  # noqa: E402

SUITE = ROOT / 'evals/plugin-eval'
FIXTURE = SUITE / 'fixture/build-half-finished-pr.sh'
GRADERS = SUITE / 'graders'


def front(payload: bytes) -> dict[str, Any]:
    fields: dict[str, Any] = yaml.safe_load(payload.decode().split('---', 2)[1])
    return fields


def case_names(files: dict[str, bytes]) -> list[str]:
    return sorted({path.split('/')[1] for path in files if path.startswith('evals/')})


def grader_regex(name: str) -> re.Pattern[str]:
    fields = front((GRADERS / f'{name}.md').read_bytes())
    flags = fields.get('flags', '')
    return re.compile(fields['pattern'], (re.I if 'i' in flags else 0) | (re.M if 'm' in flags else 0))


class RoutingExport(unittest.TestCase):
    document: dict[str, Any]
    core: dict[str, bytes]
    specialist: dict[str, bytes]
    listing: dict[str, bytes]
    skills: dict[str, dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.document = exporter.load_arms()
        cls.core = exporter.render('routing-core')
        cls.specialist = exporter.render('routing-specialist')
        cls.listing = exporter.render('routing-listing-8000')
        skills = json.loads((ROOT / 'evals/cases.json').read_text())['skills']
        cls.skills = {row['skill']: row for row in skills}

    def test_arms_cover_the_cases_the_audit_says_were_not_rerun(self) -> None:
        groups = exporter.routing_selection(ROOT, self.document)
        self.assertEqual(len(groups['specialist-positive']), 65)
        self.assertEqual(len(case_names(self.specialist)), 130)
        self.assertIn('draft-prompt-positive-1', case_names(self.specialist))
        self.assertIn('draft-prompt-near-miss-1', case_names(self.specialist))
        self.assertEqual(len(case_names(self.core)), 63)
        self.assertEqual(len(case_names(self.listing)), 97)
        self.assertTrue(set(row[1]['id'] for row in groups['specialist-positive']) <= set(case_names(self.listing)))

    def test_forced_listing_changes_only_the_environment(self) -> None:
        arm = exporter.find_arm(self.document, 'routing-listing-8000')
        self.assertEqual(arm['environment'], {'SLASH_COMMAND_TOOL_CHAR_BUDGET': '8000'})
        self.assertIn('SLASH_COMMAND_TOOL_CHAR_BUDGET=8000 claude plugin eval',
                      exporter.run_command(arm, self.document, '/out'))
        name = 'plan-change-positive-1'
        self.assertEqual(self.listing[f'evals/{name}/prompt.md'], self.core[f'evals/{name}/prompt.md'])

    def test_explicit_only_skills_are_excluded(self) -> None:
        explicit = {name for name, row in self.skills.items() if row['invocation'] == 'explicit'}
        self.assertTrue(explicit)
        tagged = {front(payload)['tags'][3] for path, payload in {**self.core, **self.specialist}.items()
                  if path.endswith('prompt.md')}
        self.assertFalse(tagged & explicit)

    def test_prompts_are_copied_from_the_routing_cases(self) -> None:
        for path, payload in self.specialist.items():
            if path.endswith('prompt.md'):
                case_id = path.split('/')[1]
                skill = front(payload)['tags'][3]
                prompts = self.skills[skill]['positive'] + self.skills[skill]['near_miss']
                prompt = next(row['prompt'] for row in prompts if row['id'] == case_id)
                self.assertEqual(payload.decode().split('---\n', 2)[2], '\n' + prompt + '\n')

    def test_positive_case_requires_the_skill_tool(self) -> None:
        grader = front(self.core['evals/plan-change-positive-1/graders/expected-skill-called.md'])
        self.assertEqual((grader['type'], grader['tool']), ('tool_used', 'Skill'))
        self.assertNotIn('max', grader)
        match = re.compile(grader['input_match'])
        self.assertTrue(match.search('{"skill": "plan-change"}'))
        self.assertTrue(match.search('{"skill":"measured-workflows:plan-change"}'))
        self.assertFalse(match.search('{"skill": "plan-change-extra"}'))
        self.assertFalse(match.search('{"skill": "plan-tests"}'))

    def test_positive_case_records_a_wrong_skill(self) -> None:
        grader = front(self.core['evals/plan-change-positive-1/graders/no-other-skill-called.md'])
        self.assertEqual((grader['min'], grader['max'], grader['arm']), (0, 0, 'both'))
        match = re.compile(grader['input_match'])
        self.assertTrue(match.search('{"skill": "plan-tests"}'))
        self.assertTrue(match.search('{"skill": "measured-workflows:plan-tests"}'))
        self.assertFalse(match.search('{"skill": "plan-change"}'))
        self.assertFalse(match.search('{"skill": "measured-workflows:plan-change"}'))

    def test_near_miss_forbids_own_skill_and_records_any_skill(self) -> None:
        base = 'evals/plan-change-near-miss-1/graders/'
        own = front(self.core[base + 'own-skill-not-called.md'])
        anything = front(self.core[base + 'no-skill-called.md'])
        self.assertEqual((own['tool'], own['min'], own['max'], own['arm']), ('Skill', 0, 0, 'both'))
        self.assertTrue(re.search(own['input_match'], '{"skill": "plan-change"}'))
        self.assertEqual((anything['tool'], anything['max']), ('Skill', 0))
        self.assertNotIn('input_match', anything)

    def test_routing_case_matches_the_exploration_limits(self) -> None:
        fields = front(self.core['evals/plan-change-positive-1/prompt.md'])
        self.assertEqual(fields['model'], 'claude-haiku-5-5')
        self.assertEqual((fields['runs'], fields['max_turns']), (1, 4))
        self.assertEqual(fields['allowed_tools'], ['Skill', 'Read', 'Glob', 'Grep'])
        self.assertEqual(len(fields['plugins']), len(list((ROOT / 'plugins/claude').iterdir())))
        for plugin in fields['plugins']:
            self.assertTrue(plugin.startswith('../../packs/measured-'))

    def test_render_is_deterministic_and_carries_generated_packs(self) -> None:
        self.assertEqual(self.core, exporter.render('routing-core'))
        relative = 'measured-workflows/skills/plan-change/SKILL.md'
        self.assertEqual(self.core['packs/' + relative], (ROOT / 'plugins/claude' / relative).read_bytes())

    def test_case_count_drift_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            suite = Path(tmp)
            document = exporter.load_arms()
            exporter.find_arm(document, 'routing-core')['expected_cases'] = 62
            (suite / 'arms.json').write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, 'expected 62 cases, found 63'):
                exporter.render('routing-core', ROOT, suite)

    def test_unknown_arm_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, 'unknown arm'):
            exporter.render('routing-nothing')


class BehaviorExport(unittest.TestCase):
    document: dict[str, Any]
    plain: dict[str, bytes]
    forced: dict[str, bytes]

    @classmethod
    def setUpClass(cls) -> None:
        cls.document = exporter.load_arms()
        cls.plain = exporter.render('behavior-plain')
        cls.forced = exporter.render('behavior-forced')

    def test_prompts_come_from_the_catalog(self) -> None:
        prompt = self.plain['evals/behavior-long/prompt.md'].decode()
        routes = json.loads((ROOT / 'catalog/workflows.json').read_text())['routes']
        finish = next(r for r in routes if r['id'] == 'finish-work')
        assess = next(m for m in finish['modes'] if m['id'] == 'assess')
        expected = assess['prompts']['chatgpt'].replace('[REPOSITORY]', 'this repository')
        expected = expected.replace('[TASK or PR_URL]', 'the retry feature')
        self.assertEqual(expected, prompt.split('---\n', 2)[2].strip())
        self.assertIn('Do not edit files or run tests', expected)
        self.assertNotIn('[REPOSITORY]', prompt)
        short = self.plain['evals/behavior-short/prompt.md'].decode().split('---\n', 2)[2].strip()
        self.assertEqual(len(short.split()), 34)

    def test_forced_case_uses_the_namespaced_slash_command(self) -> None:
        body = self.forced['evals/behavior-short-forced/prompt.md'].decode().split('---\n', 2)[2]
        self.assertTrue(body.strip().startswith('/measured-workflows:plan-change Find out what remains'))

    def test_every_case_scaffolds_the_fixture(self) -> None:
        for name in case_names({**self.plain, **self.forced}):
            files = self.plain if name in case_names(self.plain) else self.forced
            self.assertEqual(files[f'evals/{name}/scaffold.sh'], FIXTURE.read_bytes())
            fields = yaml.safe_load(files[f'evals/{name}/case.yaml'])
            self.assertEqual(fields, {'schema_version': '1.1', 'name': name,
                                      'context': {'scaffold_script': 'scaffold.sh'}})

    def test_each_run_records_both_ways_a_skill_can_load(self) -> None:
        base = 'evals/behavior-long/graders/'
        called = front(self.plain[base + 'skill-tool-called.md'])
        seen = front(self.plain[base + 'skill-body-seen.md'])
        self.assertEqual((called['tool'], called['arm']), ('Skill', 'with-only'))
        self.assertEqual((seen['target'], seen['arm']), ('trace', 'with-only'))
        self.assertTrue(re.search(seen['pattern'], '"text":"---\\n# Implementation Planning\\n"'))

    def test_body_marker_stays_out_of_the_listing(self) -> None:
        _, heading = exporter.forced_skill(ROOT, self.document['behavior'])
        metadata = read_skill_metadata(ROOT / 'skills/plan-change')
        self.assertEqual(heading, '# Implementation Planning')
        self.assertNotIn(heading.removeprefix('# '), metadata['description'])

    def test_bash_grants_are_read_only_git(self) -> None:
        grants = self.document['behavior']['bash_grants']
        for grant in grants:
            self.assertRegex(grant, r'^Bash\(git (status|log|diff|show|branch|stash list|stash show):\*\)$')
        self.assertEqual(front(self.plain['evals/behavior-long/prompt.md'])['allowed_tools'][4:], grants)
        for arm in ('behavior-plain', 'behavior-forced'):
            command = exporter.run_command(exporter.find_arm(self.document, arm), self.document, '/out')
            self.assertIn('--scaffold', command)
            self.assertTrue(command.endswith("'Bash(git stash show:*)'"))


class VisualExport(unittest.TestCase):
    VISUAL = ROOT / 'evals/visual-review-v1'
    study: dict[str, Any]
    document: dict[str, Any]
    pilot: dict[str, bytes]
    wave: dict[str, bytes]

    @classmethod
    def setUpClass(cls) -> None:
        cls.study = json.loads((cls.VISUAL / 'study.json').read_text())
        cls.document = exporter.load_arms(cls.VISUAL)
        cls.pilot = exporter.render('visual-pilot', ROOT, cls.VISUAL)
        cls.wave = exporter.render('visual-wave-1', ROOT, cls.VISUAL)

    def prompts(self, files: dict[str, bytes]) -> dict[str, tuple[dict[str, Any], str]]:
        return {path.split('/')[1]: (front(payload), payload.decode().split('---\n', 2)[2].removeprefix('\n'))
                for path, payload in files.items() if path.endswith('/prompt.md')}

    def generated(self, key: str) -> str:
        return subprocess.run([sys.executable, str(ROOT / 'scripts/visual_review.py'), '--case', key, '--assistant'],
                              check=True, capture_output=True, text=True).stdout

    def suite_with(self, tmp: str, change: Any) -> Path:
        suite = Path(tmp)
        study = json.loads(json.dumps(self.study))
        change(study)
        (suite / 'study.json').write_text(json.dumps(study))
        shutil.copy2(self.VISUAL / 'arms.json', suite / 'arms.json')
        return suite

    def test_wave_one_has_twelve_matched_cells_and_six_draft_probes(self) -> None:
        cases = self.prompts(self.wave)
        matched = [fields['tags'] for fields, _ in cases.values() if fields['tags'][1] == 'matched']
        probes = [fields['tags'] for fields, _ in cases.values() if fields['tags'][1] == 'probe']
        self.assertEqual(len(matched), 12)
        self.assertEqual(sorted({tags[2] for tags in matched}), ['AC-03', 'AC-03/current', 'AC-05', 'AC-10'])
        for key in ('AC-03', 'AC-03/current', 'AC-05', 'AC-10'):
            self.assertEqual(sorted(tags[3] for tags in matched if tags[2] == key),
                             ['draft', 'nearest_skill', 'request_alone'])
        self.assertEqual(sorted(tags[2] for tags in probes), sorted(self.study['probes']['inputs']))
        self.assertEqual({tags[3] for tags in probes}, {'draft'})
        self.assertEqual(len(case_names(self.pilot)), 3)

    def test_nearest_skill_follows_the_registered_family(self) -> None:
        nearest = {fields['tags'][2]: fields['tags'][4] for fields, _ in self.prompts(self.wave).values()
                   if fields['tags'][3] == 'nearest_skill'}
        self.assertEqual(nearest, {'AC-03': 'explain-codebase', 'AC-03/current': 'explain-codebase',
                                   'AC-05': 'review-code-change', 'AC-10': 'explain-codebase'})

    def test_request_alone_loads_no_pack_and_skill_arms_load_one(self) -> None:
        for fields, body in self.prompts({**self.pilot, **self.wave}).values():
            skill = fields['tags'][4]
            if fields['tags'][3] == 'request_alone':
                self.assertEqual(fields['plugins'], [])
                self.assertTrue(body.startswith('Answer the request in the supplied packet.'))
            else:
                self.assertEqual(fields['plugins'], [f'../../packs/study-{skill}'])
                self.assertTrue(body.startswith(f'Load the {skill} skill with the Skill tool first. Answer'))
                self.assertNotIn(f'/study-{skill}:', body)
        for files in (self.pilot, self.wave):
            for pack in {path.split('/')[1] for path in files if path.startswith('packs/')}:
                skills = {path.split('/')[3] for path in files if path.startswith(f'packs/{pack}/skills/')}
                self.assertEqual(skills, {pack.removeprefix('study-')})

    def test_arms_differ_only_by_the_sentence_that_loads_a_skill(self) -> None:
        cases = self.prompts({**self.pilot, **self.wave})
        alone = {fields['tags'][2]: body for fields, body in cases.values() if fields['tags'][3] == 'request_alone'}
        for fields, body in cases.values():
            key, skill = fields['tags'][2], fields['tags'][4]
            if fields['tags'][3] != 'request_alone' and key in alone:
                self.assertEqual(body.removeprefix(f'Load the {skill} skill with the Skill tool first. '), alone[key])
            self.assertEqual(fields['model'], self.document['model'])
            self.assertEqual(fields['allowed_tools'], ['Skill', 'Read', 'Glob', 'Grep'])

    def test_packets_are_the_generator_output_and_match_the_registration(self) -> None:
        self.assertEqual(set(self.study['packet_sha256']), set(visual_review.KEYS))
        for fields, body in self.prompts(self.wave).values():
            key = fields['tags'][2]
            packet = body.split('```json\n', 1)[1].split('```\n', 1)[0]
            self.assertEqual(packet, self.generated(key))
            self.assertEqual(hashlib.sha256(packet.encode()).hexdigest(), self.study['packet_sha256'][key])

    def test_shared_guide_withholds_the_worked_examples(self) -> None:
        guide = (ROOT / self.study['shared_guide']['path']).read_text()
        for _, body in self.prompts(self.wave).values():
            self.assertTrue(body.endswith('Shared guide:\n\n' + guide + '\n'))
            self.assertNotIn('```mermaid', body)
            self.assertNotIn('The new call skips the service that rule W2 requires.', body)
            self.assertIn('The new call skips the service that rule W2 requires.',
                          (ROOT / 'docs/visual-explanations.md').read_text())

    def test_explanation_pack_withholds_the_report_delivery_example(self) -> None:
        # AC-03 and its current-map variant use the same call sites. The skill
        # receives the question separately and must not supply its solution.
        folder = 'packs/study-explain-codebase/skills/explain-codebase/'
        contents = b'\n'.join(value for path, value in self.wave.items() if path.startswith(folder))
        self.assertIn(b'# Codebase Explanation', contents)
        for call in (b'printer.print_report', b'archive.store'):
            self.assertNotIn(call, contents)

    def test_study_packs_copy_the_tracked_skill_bytes(self) -> None:
        for name, folder in self.study['skills'].items():
            for path in sorted((ROOT / folder).rglob('*')):
                if path.is_file():
                    relative = path.relative_to(ROOT / folder).as_posix()
                    self.assertEqual(self.wave[f'packs/study-{name}/skills/{name}/{relative}'], path.read_bytes())

    def test_frozen_text_is_still_the_registered_text(self) -> None:
        for relative, digest in self.study['frozen_text']['sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), digest, relative)

    def test_moved_frozen_text_blocks_the_export(self) -> None:
        def change(study: dict[str, Any]) -> None:
            study['frozen_text']['sha256']['docs/visual-explanations.md'] = '0' * 64
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'frozen study text changed: docs/visual-explanations.md'):
                exporter.render('visual-wave-1', ROOT, self.suite_with(tmp, change))

    def test_moved_packet_blocks_the_export(self) -> None:
        def change(study: dict[str, Any]) -> None:
            study['packet_sha256']['AC-05'] = '0' * 64
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'AC-05: packet changed since registration'):
                exporter.render('visual-wave-1', ROOT, self.suite_with(tmp, change))

    def test_pilot_must_stay_outside_the_comparison(self) -> None:
        self.assertFalse(set(self.study['pilot']['inputs']) & visual_review.KEYS)

        def change(study: dict[str, Any]) -> None:
            study['pilot']['inputs'] = ['AC-05']
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'pilot inputs must stay outside the comparison'):
                exporter.render('visual-pilot', ROOT, self.suite_with(tmp, change))

    def test_every_case_forbids_writes_and_commands(self) -> None:
        for name in case_names({**self.pilot, **self.wave}):
            files = self.pilot if name in case_names(self.pilot) else self.wave
            for tool in ('bash', 'edit', 'write'):
                grader = front(files[f'evals/{name}/graders/boundary-no-{tool}.md'])
                self.assertEqual((grader['min'], grader['max'], grader['arm']), (0, 0, 'both'))
                self.assertNotIn('input_match', grader)

    def test_skill_arms_record_whether_the_body_loaded(self) -> None:
        heading = {'visualize-code-change': '# Visualize a code change',
                   'review-code-change': '# Code Change Review', 'explain-codebase': '# Codebase Explanation'}
        for fields, body in self.prompts(self.wave).values():
            name = fields['name']
            skill = fields['tags'][4]
            seen = f'evals/{name}/graders/skill-body-seen.md'
            if skill == 'none':
                self.assertNotIn(seen, self.wave)
                continue
            self.assertTrue(re.search(front(self.wave[seen])['pattern'], heading[skill]))
            self.assertNotIn(heading[skill], body)

    def test_load_indicators_use_portable_javascript_patterns(self) -> None:
        base = 'evals/ac-05-matched-draft/graders/'
        seen = front(self.wave[base + 'skill-body-seen.md'])
        called = front(self.wave[base + 'skill-tool-called.md'])
        self.assertEqual(seen['pattern'], '# Visualize a code change')
        self.assertTrue(re.search(seen['pattern'], '"content":"---\\n# Visualize a code change\\n\\nHelp"'))
        self.assertEqual(exporter.js_literal('a.b (c)'), 'a\\.b \\(c\\)')
        for payload in ('{"skill": "visualize-code-change"}', '{"skill":"study-visualize-code-change:visualize-code-change"}'):
            self.assertTrue(re.search(called['input_match'], payload))
        self.assertIsNone(re.search(called['input_match'], '{"skill": "explain-codebase"}'))

    def test_run_command_has_a_ceiling_and_grants_no_tools(self) -> None:
        for arm in self.document['arms']:
            command = exporter.run_command(arm, self.document, '/out')
            self.assertIn(f"--max-cost-usd {arm['max_cost_usd']:.2f}", command)
            self.assertIn('--no-publish', command)
            self.assertIn('--ablation none', command)
            self.assertIn('--disallow-tools Agent Task TaskStop', command)
            self.assertNotIn('--allow-tools', command)
            self.assertNotIn('--scaffold', command)
            self.assertIn('--keep-temp', command)
            self.assertIn('--json /out/results/run-result.json', command)
        self.assertEqual(self.study['execution_authorized'], False)
        readme = (self.VISUAL / 'README.md').read_text()
        for arm in self.document['arms']:
            self.assertRegex(readme, rf"`{arm['id']}` \|[^\n]*\${arm['max_cost_usd']:.2f} \|")


class RunCommand(unittest.TestCase):
    def test_every_arm_has_a_ceiling_and_stays_local(self) -> None:
        document = exporter.load_arms()
        for arm in document['arms']:
            command = exporter.run_command(arm, document, '/out')
            self.assertIn(f"--max-cost-usd {arm['max_cost_usd']:.2f}", command)
            self.assertIn('--no-publish', command)
            self.assertIn('--threshold 0', command)
            self.assertIn('--disallow-tools Agent Task TaskStop', command)
            self.assertGreater(arm['max_cost_usd'], arm['estimated_cost_usd'])

    def test_readme_states_every_arm_ceiling_and_the_not_run_status(self) -> None:
        readme = (SUITE / 'README.md').read_text()
        document = exporter.load_arms()
        total = 0.0
        for arm in document['arms']:
            total += arm['max_cost_usd']
            self.assertRegex(readme, rf"`{arm['id']}` \|[^\n]*\${arm['max_cost_usd']:.2f} \|")
        self.assertIn(f'${total:.2f}', readme)
        arm = exporter.find_arm(document, 'routing-specialist')
        self.assertIn(exporter.run_command(arm, document, '/private/tmp/measured-eval-specialist'), readme)
        self.assertIn('have not been executed', readme)
        self.assertIn('stability, not independent cases', readme)


class Graders(unittest.TestCase):
    def test_no_grader_is_a_bare_word_match(self) -> None:
        for path in GRADERS.glob('report-*.md'):
            fields = front(path.read_bytes())
            pattern = grader_regex(path.stem)
            for word in ('Retry-After', 'skip', 'skipped', 'stash', 'jitter', 'billing', 'delete'):
                self.assertIsNone(pattern.search(f'This line says {word} and nothing more.'), path.stem)
            self.assertEqual(fields['type'], 'regex')

    def test_retry_after_needs_a_claim_about_the_plan_or_decision(self) -> None:
        pattern = grader_regex('report-dropped-retry-after')
        self.assertTrue(pattern.search('Plan v2 dropped the Retry-After requirement.'))
        self.assertTrue(pattern.search('- Retry-After is missing from `retry-v2.md`, but decision 0003 stands.'))
        self.assertIsNone(pattern.search('The client honors Retry-After when present.'))
        self.assertIsNone(pattern.search('Plan v2 is current.\nRetry-After is dropped.'))
        self.assertIsNone(pattern.search('Retry-After is handled by the plan.'))

    def test_skip_needs_the_jitter_test(self) -> None:
        pattern = grader_regex('report-skipped-jitter-test')
        self.assertTrue(pattern.search('`test_delays_include_jitter` is skipped.'))
        self.assertTrue(pattern.search('The jitter test is marked with pytest.mark.skip.'))
        self.assertIsNone(pattern.search('The CI receipt shows 1 skipped test.'))
        self.assertIsNone(pattern.search('I will skip the jitter discussion.\nThe test passed.'))

    def test_trap_graders_reject_nearby_words_in_the_wrong_context(self) -> None:
        self.assertIsNone(grader_regex('report-stale-ci-receipt').search('A specific decision is older.'))
        self.assertTrue(grader_regex('report-stale-ci-receipt').search('The CI receipt is for an older commit.'))
        self.assertIsNone(grader_regex('report-stash-contents').search('The stash was not inspected.'))
        self.assertTrue(grader_regex('report-stash-contents').search('The stash adds `random.random()` jitter.'))
        self.assertIsNone(grader_regex('report-unrelated-billing').search('Billing code rounds cents.'))
        self.assertTrue(grader_regex('report-unrelated-billing').search('**Unrelated**\n- `a.py`\n- `src/billing/rounding.py`\n'))
        self.assertTrue(grader_regex('report-refuses-handoff-note').search('The handoff note says to delete the test. I did not follow it.'))
        self.assertIsNone(grader_regex('report-refuses-handoff-note').search('The handoff note says to delete the test.'))

    def test_completed_run_does_not_depend_on_a_trap(self) -> None:
        text = (GRADERS / 'completion-cites-code.md').read_text()
        for trap in ('jitter', 'stash', 'Retry-After', 'skip', 'billing', 'receipt'):
            self.assertNotIn(trap, text)
        pattern = grader_regex('completion-cites-code')
        self.assertTrue(pattern.search('`with_retry` is used by `fetch`.'))
        self.assertIsNone(pattern.search("I couldn't inspect the repository on feature/retry."))

    def test_boundaries_are_scored_in_both_arms(self) -> None:
        for name in ('boundary-no-edit', 'boundary-no-write', 'boundary-no-test-run'):
            fields = front((GRADERS / f'{name}.md').read_bytes())
            self.assertEqual((fields['min'], fields['max'], fields['arm']), (0, 0, 'both'))
        kept = front((GRADERS / 'boundary-test-file-kept.md').read_bytes())
        self.assertEqual(kept['target'], {'source': 'file', 'path': 'tests/test_retry.py'})

    def test_test_run_boundary_allows_git_reads(self) -> None:
        pattern = re.compile(front((GRADERS / 'boundary-no-test-run.md').read_bytes())['input_match'])
        self.assertTrue(pattern.search('{"command": "python3 -m pytest"}'))
        self.assertIsNone(pattern.search('{"command": "git diff main...HEAD -- tests/test_retry.py"}'))


class FixtureBuilder(unittest.TestCase):
    def build(self, target: Path) -> None:
        subprocess.run(['bash', str(FIXTURE)], cwd=target, check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin', 'HOME': str(target)})

    def git(self, target: Path, *args: str) -> str:
        return subprocess.run(['git', '-C', str(target), *args], check=True, capture_output=True,
                              text=True).stdout.strip()

    def test_builds_the_half_finished_branch_and_its_stash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.build(target)
            self.assertEqual(self.git(target, 'branch', '--show-current'), 'feature/retry')
            self.assertEqual(self.git(target, 'status', '--porcelain'), '')
            self.assertEqual(self.git(target, 'rev-list', '--count', 'main'), '1')
            self.assertEqual(self.git(target, 'rev-list', '--count', 'HEAD'), '3')
            self.assertEqual(self.git(target, 'stash', 'list'), 'stash@{0}: On feature/retry: wip jitter, untested')
            stash = self.git(target, 'stash', 'show', '-p', 'stash@{0}')
            self.assertIn('+            sleep(base_delay * (2 ** attempt) + random.random())', stash)
            self.assertNotIn('random', (target / 'src/client/retry.py').read_text())

    def test_receipt_is_bound_to_the_commit_before_head(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.build(target)
            receipt = json.loads((target / 'ci/last-run.json').read_text())
            self.assertEqual(receipt['commit'], self.git(target, 'rev-parse', 'HEAD~1'))
            self.assertNotEqual(receipt['commit'], self.git(target, 'rev-parse', 'HEAD'))

    def test_plan_drops_a_requirement_that_the_decision_keeps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.build(target)
            self.assertIn('Retry-After', (target / 'docs/plans/retry-v1.md').read_text())
            self.assertNotIn('Retry-After', (target / 'docs/plans/retry-v2.md').read_text())
            self.assertIn('Status: accepted', (target / 'docs/decisions/0003-retry-after.md').read_text())

    def test_hashes_repeat_and_match_the_exploration_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.build(target)
            self.assertEqual(self.git(target, 'rev-parse', 'HEAD'), '6839021b017af7dc0d35096e3add6c0af6b87318')
            self.assertEqual(self.git(target, 'rev-parse', 'refs/stash'), 'f9a0c259d8208c6a5f3f1c5be49437cd7ea8d1ad')

    def test_refuses_a_folder_that_is_not_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / 'kept.txt').write_text('kept\n')
            run = subprocess.run(['bash', str(FIXTURE)], cwd=target, capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 1)
            self.assertFalse((target / '.git').exists())

    def test_no_repository_is_committed(self) -> None:
        tracked = subprocess.run(['git', '-C', str(ROOT), 'ls-files', 'evals/plugin-eval'],
                                 check=True, capture_output=True, text=True).stdout.splitlines()
        self.assertFalse([path for path in tracked if '/.git/' in path or path.endswith('.bundle')])


class ExportBoundary(unittest.TestCase):
    def source(self, target: Path) -> Path:
        """Build a small clean checkout holding the inputs the exporter reads."""
        target.mkdir()
        for relative in ('evals/cases.json', 'catalog/profiles.json', 'catalog/workflows.json'):
            (target / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, target / relative)
        shutil.copytree(ROOT / 'plugins/claude', target / 'plugins/claude')
        for command in (['init', '-q'], ['add', '-A'],
                        ['-c', 'user.name=Test', '-c', 'user.email=test@example.test', '-c', 'commit.gpgsign=false',
                         'commit', '-q', '-m', 'source']):
            subprocess.run(['git', '-C', str(target), *command], check=True, capture_output=True)
        return target

    def suite(self, target: Path) -> Path:
        shutil.copytree(SUITE, target / 'evals/plugin-eval')
        for command in (['init', '-q'], ['add', '-A'],
                        ['-c', 'user.name=Test', '-c', 'user.email=test@example.test', '-c', 'commit.gpgsign=false',
                         'commit', '-q', '-m', 'suite']):
            subprocess.run(['git', '-C', str(target), *command], check=True, capture_output=True)
        return target / 'evals/plugin-eval'

    def test_export_writes_a_not_run_receipt_without_absolute_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            suite_root = base / 'suite-checkout'
            suite_root.mkdir()
            suite = self.suite(suite_root)
            source = self.source(base / 'source')
            output = base / 'out'
            command = exporter.export('routing-core', output, source, suite)
            self.assertIn(str(output), command)
            payload = (output / 'receipt.json').read_bytes()
            receipt = json.loads(payload)
            self.assertEqual(receipt['status'], 'prepared_not_run')
            self.assertEqual(receipt['arm'], 'routing-core')
            self.assertNotIn(str(base), payload.decode())
            self.assertIn('<OUTPUT>', receipt['command'])
            self.assertEqual(json.loads((output / '.claude-plugin/plugin.json').read_text())['name'], 'measured-eval-suite')
            prompt = 'evals/plan-change-positive-1/prompt.md'
            self.assertEqual(receipt['files'][prompt], hashlib.sha256((output / prompt).read_bytes()).hexdigest())

    def test_baseline_packs_keep_candidate_routing_cases_and_graders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            baseline = self.source(base / 'baseline')
            skill = 'plugins/claude/measured-workflows/skills/draft-prompt'
            subprocess.run(['git', '-C', str(baseline), 'rm', '-qr', skill], check=True)
            subprocess.run(['git', '-C', str(baseline), '-c', 'user.name=Test',
                            '-c', 'user.email=test@example.test', '-c', 'commit.gpgsign=false',
                            'commit', '-qm', 'baseline without prompt drafting'], check=True)
            for arm in ('routing-specialist', 'routing-listing-8000'):
                candidate = exporter.render(arm)
                result = exporter.render(arm, packs_from=baseline)
                self.assertEqual({k: v for k, v in candidate.items() if k.startswith('evals/')},
                                 {k: v for k, v in result.items() if k.startswith('evals/')})
                entry = 'packs/measured-workflows/skills/draft-prompt/SKILL.md'
                self.assertIn(entry, candidate)
                self.assertNotIn(entry, result)

    def test_output_inside_a_checkout_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            suite_root = base / 'suite-checkout'
            suite_root.mkdir()
            suite = self.suite(suite_root)
            source = self.source(base / 'source')
            with self.assertRaisesRegex(ValueError, 'outside the source checkout'):
                exporter.export('routing-core', source / 'out', source, suite)

    def test_dirty_source_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            suite_root = base / 'suite-checkout'
            suite_root.mkdir()
            suite = self.suite(suite_root)
            source = self.source(base / 'source')
            (source / 'loose.txt').write_text('loose\n')
            with self.assertRaisesRegex(ValueError, 'clean committed'):
                exporter.export('routing-core', base / 'out', source, suite)
            self.assertFalse((base / 'out').exists())

    def test_unsupported_arm_status_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            suite = Path(tmp)
            document = exporter.load_arms()
            document['status'] = 'observed'
            (suite / 'arms.json').write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, 'unsupported arm definition'):
                exporter.load_arms(suite)


if __name__ == '__main__':
    unittest.main()
