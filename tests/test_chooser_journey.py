"""Task discovery and balanced completion regressions; not model observations."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, cast
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import discovery  # noqa: E402


def current_catalog() -> dict[str, Any]:
    """Exercise canonical routes before their generated source pin is updated."""
    catalog = cast(dict[str, Any], json.loads((ROOT / discovery.EXPORT).read_text()))
    registry = json.loads((ROOT / discovery.REGISTRY).read_text())
    for route in registry['routes']:
        route['search_skills'] = discovery.route_skill_ids(route)
    catalog['routes'] = registry['routes']
    return catalog


def search_routes(queries: list[str], catalog: dict[str, Any] | None = None) -> list[list[str]]:
    program = """const {searchDiscovery} = require(process.argv[1]);
    const fs = require('node:fs'); const data = JSON.parse(fs.readFileSync(0, 'utf8'));
    console.log(JSON.stringify(data.queries.map(q =>
      searchDiscovery(data.catalog, q).routes.map(r => r.id))));"""
    result = subprocess.run(
        ['node', '-e', program, str(ROOT / 'scripts/discovery-search.js')],
        input=json.dumps({'catalog': catalog if catalog is not None else current_catalog(),
                          'queries': queries}),
        text=True, capture_output=True, check=True,
    )
    return cast(list[list[str]], json.loads(result.stdout))


class JourneySearchTests(unittest.TestCase):
    def assert_first_routes(self, cases: dict[str, str]) -> None:
        for query, found in zip(cases, search_routes(list(cases)), strict=True):
            with self.subTest(query=query):
                self.assertEqual([cases[query]], found[:1], found)

    def test_every_workflow_from_an_ordinary_question(self) -> None:
        cases = {
            "Can we pick this back up tomorrow?": "finish-work",
            "How does this code work?": "understand",
            "Help me break this feature into steps.": "plan",
            "Why is CI failing on my branch?": "diagnose",
            "Please look over this patch before I submit it.": "review",
            "Is the fix actually live yet?": "verify",
            "Can you update my draft pull request with these fixes?": "maintain-pr",
            "Help me word a request for my assistant.": "draft-prompt",
            "Is my prompt missing anything?": "prompt-review",
            "How should the menu transition feel?": "motion",
            "Is this proposal ready to build?": "understand-design",
            "Do the docs match the implementation today?": "reconcile",
            "Can we bump this library safely?": "upgrade-dependency",
            "Split this module without changing its behavior.": "refactor",
            "Why is this SQL query so slow?": "diagnose-data-query",
            "Could rerunning this job duplicate records?": "review-data-replay",
            "This test sometimes fails on CI.": "diagnose-nondeterminism",
            "Two reviewers want opposite changes.": "resolve-review-conflict",
            "Help me get this patch ready for reviewers.": "prepare-review",
            "How should I respond to this reviewer?": "resolve-feedback",
            "Who would be affected if we removed this endpoint?": "assess-impact",
            "What did we learn from the rollout?": "learn-release",
        }
        self.assertEqual(set(cases.values()), {r['id'] for r in current_catalog()['routes']})
        self.assert_first_routes(cases)

    def test_existing_evaluations_by_task_instead_of_skill_name(self) -> None:
        # Use real fixture prompts. Shared skills do not imply identical routes.
        records = json.loads((ROOT / 'evals/cases.json').read_text())['skills']
        prompts = {p['id']: p['prompt'] for s in records for p in s['positive']}
        by_task = {
            'understand': ['explain-codebase-positive-1', 'explain-codebase-positive-2',
                           'explain-codebase-positive-3'],
            'assess-impact': ['assess-change-impact-positive-1', 'assess-change-impact-positive-2'],
            'refactor': ['design-module-interface-positive-1', 'design-module-interface-positive-2',
                         'design-module-interface-positive-3', 'design-module-interface-vertical-slice-1'],
            'motion': ['design-web-motion-positive-1', 'design-web-motion-positive-2', 'design-web-motion-positive-3'],
            'diagnose-nondeterminism': ['diagnose-failure-positive-1', 'diagnose-failure-positive-2',
                                        'diagnose-failure-operational-positive-3'],
            'diagnose': ['diagnose-performance-positive-1', 'diagnose-performance-positive-3'],
            'draft-prompt': ['draft-prompt-positive-4'],
            'learn-release': ['learn-after-launch-positive-1'],
            'plan': ['plan-change-positive-2', 'plan-change-positive-3', 'plan-change-vertical-slice-1'],
            'review': ['review-code-change-positive-2', 'review-code-change-positive-3'],
            'prompt-review': ['review-engineering-prompt-positive-3'],
            'diagnose-data-query': ['stack-gcp-data-positive-1'],
            'review-data-replay': ['stack-gcp-data-positive-2'],
            'verify': ['verify-claims-positive-1', 'verify-claims-positive-2', 'verify-claims-positive-3'],
        }
        cases = {prompts[key]: route for route, keys in by_task.items() for key in keys}
        depth = json.loads((ROOT / 'evals/workflow-depth/cases.json').read_text())['cases']
        cases.update({c['prompt']: c['candidate_route'] for c in depth if c['kind'] == 'useful'})
        self.assert_first_routes(cases)
        # General capacity planning has no query, engine, or failure to investigate.
        self.assertEqual([[]], search_routes([prompts['diagnose-performance-positive-2']]))

    def test_explanation_and_neighboring_intents(self) -> None:
        self.assert_first_routes({
            'How does this work?': 'understand',
            'Explain this codebase': 'understand',
            'Trace request flow': 'understand',
            'What does this module do?': 'understand',
            'Walk me through the codebase.': 'understand',
            'Review a change to the package model': 'review',
            'Please prepare my change for code review.': 'prepare-review',
            'Why does the test pass locally but fail in CI?': 'diagnose-nondeterminism',
        })
        rows = json.loads((ROOT / 'evals/cases.json').read_text())['skills']
        explain = next(row for row in rows if row['skill'] == 'explain-codebase')
        negatives = [p['prompt'] for p in explain['near_miss']] + [
            'fix the request flow', 'review the package model', 'How does this workflow fail?',
            'trace the failing request in production', 'fix state changes',
        ]
        for query, found in zip(negatives, search_routes(negatives), strict=True):
            self.assertNotIn('understand', found, query)

    def test_leading_task_outranks_the_subject_of_that_task(self) -> None:
        self.assert_first_routes({
            'Write a prompt to review this patch.': 'draft-prompt',
            'Draft a prompt to explain this codebase.': 'draft-prompt',
            'Could you please check this prompt: "Why did the build break?"': 'prompt-review',
            'Improve this prompt: update my draft pull request.': 'prompt-review',
            'Review this patch for a latency regression.': 'review',
            'CI failed, find the root cause.': 'diagnose',
            'Blank screen. Verify the fix.': 'verify',
            'Review a change to how this request flows.': 'review',
            'Verify the fix for the blank screen.': 'verify',
            'What could break if I upgrade this dependency?': 'assess-impact',
            'Please review this PR before you write a prompt.': 'review',
            'Please prepare my change for code review.': 'prepare-review',
        })

    def test_prompt_requests_outrank_embedded_tasks_after_conversational_prefixes(self) -> None:
        self.assert_first_routes({
            'Help me draft a prompt to review this patch.': 'draft-prompt',
            'Can you help me draft a prompt to explain this codebase?': 'draft-prompt',
            'I want to draft a prompt to update my draft pull request.': 'draft-prompt',
            'How do I write a prompt to review this patch?': 'draft-prompt',
            'Please help me check this prompt: update my draft pull request.': 'prompt-review',
            'I need you to check this prompt: why did the build break?': 'prompt-review',
            'Improve my prompt: update my draft pull request.': 'prompt-review',
            'Help me draft a prompt to update my draft pull request.': 'draft-prompt',
            'I need help drafting a prompt to review my PR.': 'draft-prompt',
            'I need help writing a prompt to review my PR.': 'draft-prompt',
            'Help me phrase a reusable instruction to review my pull request': 'draft-prompt',
            'Help me word a request to update my draft pull request': 'draft-prompt',
            'Repair prompt: update my draft pull request': 'prompt-review',
            'Please review this patch that mentions draft-prompt.': 'review',
            'Check this prompt: use draft-prompt to review this patch.': 'prompt-review',
        })

    def test_explicit_skill_selection_precedes_the_embedded_operation(self) -> None:
        cases = [
            ('Use `draft-prompt` to review this change', 'draft-prompt'),
            ('Use draft-prompt to update my draft pull request', 'draft-prompt'),
            ('$measured-workflows:draft-prompt update my draft pull request', 'draft-prompt'),
            ('/measured-workflows:draft-prompt review this patch', 'draft-prompt'),
            ('Please use review-code-change to check for duplicate writes', 'review'),
            ('Invoke code-change-review on this latency regression', 'review'),
            ('Use review-engineering-prompt to review this patch', 'prompt-review'),
        ]
        results = search_routes([query for query, _ in cases])
        for (query, expected), found in zip(cases, results, strict=True):
            with self.subTest(query=query):
                self.assertEqual([expected], found)

    def test_shared_selectors_keep_relevant_workflows_and_exclude_unrelated_tasks(self) -> None:
        self.assert_first_routes({
            'Use verify-claims to review this patch': 'verify',
            'Use verify-claims to check whether the docs match the code': 'reconcile',
            'Use diagnose-failure for the flaky test in this new wrapper': 'diagnose-nondeterminism',
            'Use diagnose-failure for this latency regression': 'diagnose',
            'Use plan-change to plan a feature to review my PR': 'plan',
        })
        queries = ['Use verify-claims to review this patch', 'Use plan-change to review my PR']
        for query, found in zip(queries, search_routes(queries), strict=True):
            self.assertTrue(found, query)
            self.assertNotIn('review', found, query)
            self.assertNotIn('maintain-pr', found, query)

    def test_review_keeps_priority_over_technical_topics(self) -> None:
        requests = ['Review this change', 'Review my PR', 'Review a PR',
                    'Check my PR', 'Review this code', 'Review the patch']
        topics = ['a latency regression', 'duplicate writes', 'a new wrapper', 'a blank screen']
        self.assert_first_routes({f'{request} for {topic}': 'review'
                                  for request in requests for topic in topics})
        self.assert_first_routes({
            'Please review this change to update the draft PR': 'review',
            'Can you review this change to rerun this pipeline?': 'review',
            'Review my PR to update the draft PR': 'review',
            'Inspect this change to update my draft pull request': 'review',
            'Look over this patch to update my draft pull request': 'review',
            'I need a code review for a latency regression': 'review',
            'Review my code for a latency regression': 'review',
            'Review our PR for a new wrapper': 'review',
            'Can you review a patch for duplicate writes?': 'review',
            'Diagnose this latency regression': 'diagnose',
            'Could rerunning this job cause duplicate writes?': 'review-data-replay',
            'Prepare my change for code review': 'prepare-review',
            'Address code review feedback': 'resolve-feedback',
            'Review my prompt about a new wrapper': 'prompt-review',
        })

    def test_neighboring_requests_change_the_operation_on_the_same_subject(self) -> None:
        pairs = [
            ('understand', 'Explain this codebase so we can improve the save path. What works well and what would you verify first?',
             'refactor', 'Split this module without changing behavior in the save path. Compare smaller interfaces.'),
            ('plan', 'Plan this feature for the save path. Include rollback steps.',
             'understand-design', 'Review this proposal for the save path. Is the design ready to implement?'),
            ('diagnose', 'Find the root cause of this build failure in CI.',
             'diagnose-nondeterminism', 'Why is CI failing only in parallel? The same test passes alone.'),
            ('draft-prompt', 'Write a prompt to review my PR for duplicate writes.',
             'prompt-review', 'Review my prompt to check my PR for duplicate writes.'),
            ('review', 'Review my PR for a bug in the retry path.',
             'prepare-review', 'Prepare this PR for review of the retry path. Do not launch a reviewer.'),
            ('resolve-feedback', 'Respond to this reviewer about duplicate writes. Draft a reply only.',
             'resolve-review-conflict', 'Two reviewers want opposite changes to prevent duplicate writes. Which constraint wins?'),
            ('verify', 'Verify the fix for duplicate writes against the deployed revision.',
             'reconcile', 'Do the docs match the implementation of the fix for duplicate writes?'),
            ('diagnose-data-query', 'Why is this query slow when we rerun this pipeline? Inspect the plan.',
             'review-data-replay', 'Could rerunning this job cause duplicate writes even with a fast SQL plan?'),
            ('finish-work', 'What is still open on this draft PR? Just assess it.',
             'maintain-pr', 'Update my draft pull request with the reviewed fix.'),
            ('upgrade-dependency', 'Can we upgrade this dependency without changing behavior?',
             'assess-impact', 'Who would be affected if we upgrade this dependency?'),
            ('motion', 'Design a transition for the menu after we shipped the new navigation.',
             'learn-release', 'What did we learn after shipping the menu transition?'),
            ('understand', 'Explain the current save path before we plan a migration.',
             'plan', 'Plan a migration of the current save path.'),
            ('review', 'Review this patch for regressions in the save path.',
             'assess-impact', 'Which services are affected by this patch to the save path?'),
            ('resolve-feedback', 'Address these comments about a flaky test in the patch.',
             'review', 'Review this patch for a flaky test.'),
        ]
        cases = {q: route for a, x, b, y in pairs for q, route in ((x, a), (y, b))}
        self.assertEqual({r['id'] for r in current_catalog()['routes']}, set(cases.values()))
        self.assert_first_routes(cases)

    def test_review_replies_outrank_the_subject_of_the_comment(self) -> None:
        self.assert_first_routes({
            'Can we reply to the reviewer about duplicate writes?': 'resolve-feedback',
            'Respond to the reviewer about duplicate writes': 'resolve-feedback',
            'Draft a response to the reviewer about duplicate writes.': 'resolve-feedback',
            'Write a reply to this reviewer about a flaky test.': 'resolve-feedback',
            'Draft a prompt to reply to the reviewer about duplicate writes.': 'draft-prompt',
            'Review my PR for duplicate writes.': 'review',
        })

    def test_specific_failure_evidence_refines_general_diagnosis(self) -> None:
        self.assert_first_routes({
            'Why does CI fail only in parallel?': 'diagnose-nondeterminism',
            'Why is CI failing? It only fails in parallel.': 'diagnose-nondeterminism',
            'Why is CI failing? It only fails in parallel. Do not edit.': 'diagnose-nondeterminism',
            'Why is CI failing when the test fails only in parallel?': 'diagnose-nondeterminism',
            'Why is CI failing? This is not a flaky test.': 'diagnose',
            "Why is CI failing? It isn't an intermittent failure.": 'diagnose',
            'Why is CI failing? Draft a prompt to investigate a flaky test.': 'diagnose',
            'Find the root cause of this flaky test.': 'diagnose-nondeterminism',
            'Why is CI failing on this branch?': 'diagnose',
            'Review this patch for a test that fails only in parallel.': 'review',
            'Draft a prompt to find the root cause of a flaky test.': 'draft-prompt',
        })

    def test_skill_contrasts_pair_a_positive_with_a_neighbor_near_miss(self) -> None:
        # These are chooser outcomes. The paired fixtures also specify the
        # intended skill for separate client evaluations.
        records = json.loads((ROOT / 'evals/cases.json').read_text())['skills']
        skills = {s['skill']: s for s in records}
        routes = {r['primary_skill']: r['id'] for r in current_catalog()['routes']}
        cases: dict[str, str] = {}
        for left, right in [
            ('explain-codebase', 'design-module-interface'),
            ('explain-codebase', 'investigate-design-rationale'),
            ('draft-prompt', 'review-engineering-prompt'),
            ('diagnose-performance', 'stack-gcp-data'),
        ]:
            for wanted, other in ((left, right), (right, left)):
                prompt = next(c['prompt'] for c in skills[wanted]['positive']
                              if c['id'] == f'{wanted}-over-{other}')
                avoid = next(c['prompt'] for c in skills[other]['near_miss']
                             if c['id'] == f'{other}-avoid-for-{wanted}')
                self.assertEqual(prompt, avoid)
                self.assertNotIn(prompt, {c['prompt'] for c in skills[other]['positive']})
                if wanted == 'investigate-design-rationale':
                    # No dedicated historical-intent route in this chooser.
                    self.assertEqual([[]], search_routes([prompt]))
                else:
                    cases[prompt] = routes[wanted]
        self.assert_first_routes(cases)

    def test_each_task_phrase_finds_its_declared_route(self) -> None:
        catalog = current_catalog()
        pairs = [(phrase, route['id']) for route in catalog['routes']
                 for phrase in route['task_phrases']]
        self.assertEqual(len(pairs), len(dict(pairs)))
        self.assert_first_routes(dict(pairs))

    def test_explanation_scope_survives_ordinary_and_native_copy(self) -> None:
        route = next(r for r in current_catalog()['routes'] if r['id'] == 'understand')
        self.assertEqual(['assess'], [m['id'] for m in route['modes']])
        for client, prompt in route['modes'][0]['prompts'].items():
            for text in (prompt, discovery.ordinary_prompt(prompt, client)):
                self.assertIn('test results and observed runtime effects', text)
                self.assertIn('If asked to improve', text)
                self.assertIn('or identify missing evidence', text)
                self.assertIn('what to preserve', text)
                self.assertIn('how to verify', text)
                self.assertIn('A deployment alone cannot prove traffic or success.', text)
                self.assertIn('Do not edit files, run checks, or publish.', text)

    def test_task_phrases_preserve_existing_catalog_lookups(self) -> None:
        catalog = current_catalog()
        queries = {q for r in catalog['routes'] for q in [r['label'], *r['search_phrases']]}
        queries.update(q for s in catalog['skills'] for q in [s['label'], s['id'], *s['historical_names']])
        ordered = sorted(queries)
        actual = search_routes(ordered, catalog)
        for route in catalog['routes']:
            route.pop('task_phrases', None)
        for query, old, new in zip(ordered, search_routes(ordered, catalog), actual, strict=True):
            self.assertEqual(old, new, query)

    def test_task_phrases_must_be_specific_and_unambiguous(self) -> None:
        data = current_catalog()
        known = {s['id'] for s in data['skills']}
        data['routes'][1]['task_phrases'] = ['trace request flow']
        for invalid in ('partial', [], [''], [42], ['code'], ['trace REQUEST-flow']):
            data['routes'][0]['task_phrases'] = invalid
            with self.subTest(invalid=invalid):
                self.assertTrue(any('task_phrases' in e for e in discovery.registry_errors(data, known)))

    def test_task_sentences_rank_relevant_routes_without_selecting_authority(self) -> None:
        cases = [
            ("write a prompt to compare schedules", "draft-prompt"),
            ("draft-prompt", "draft-prompt"),
            ("check this prompt", "prompt-review"),
            ("CI is red and the cause is unknown", "diagnose"),
            ("Why did CI fail on this branch?", "diagnose"),
            ("Explain the save path before changing it", "understand"),
            ("Please explain how saving works", "understand"),
            ("Fix this failing test", "diagnose"),
            ("The tests passed yesterday; what needs rerunning?", "verify"),
            ("Finish this PR", "finish-work"),
            ("Check the pull request for defects", "review"),
            ("code review", "review"),
            ("pull request review", "review"),
            ("review this PR", "review"),
            ("Please review this PR before we merge", "review"),
        ]
        for (query, expected), actual in zip(cases, search_routes([q for q, _ in cases]), strict=True):
            with self.subTest(query=query):
                self.assertTrue(actual, 'No route found')
                self.assertEqual(expected, actual[0])

    def test_more_specific_contained_phrase_wins_without_changing_equal_ties(self) -> None:
        catalog = {'skills': [], 'routes': [
            {'id': 'review', 'label': 'Review a change',
             'search_phrases': ['code review'], 'search_skills': []},
            {'id': 'prepare-review', 'label': 'Prepare a change for review',
             'search_phrases': ['prepare my change for code review'], 'search_skills': []},
            {'id': 'same-specificity', 'label': 'Prepare a review packet',
             'search_phrases': ['prepare my change for code review'], 'search_skills': []},
        ]}
        queries = ['Please prepare my change for code review.', 'code review']
        self.assertEqual([
            ['prepare-review', 'same-specificity', 'review'],
            ['review', 'prepare-review', 'same-specificity'],
        ], search_routes(queries, catalog))

    def test_review_lifecycle_intents_select_the_matching_task(self) -> None:
        cases = [
            ('Prepare my change for review', 'prepare-review'),
            ('Please prepare my change for code review.', 'prepare-review'),
            ('Prepare a review packet for this patch', 'prepare-review'),
            ('request-review', 'prepare-review'),
            ('Address review feedback', 'resolve-feedback'),
            ('Please assess the code review feedback before editing.', 'resolve-feedback'),
            ('A reviewer says this needs fixing', 'resolve-feedback'),
            ('address comments', 'resolve-feedback'),
            ('address-review', 'resolve-feedback'),
            ('systems thinking', 'assess-impact'),
            ('What else might break?', 'assess-impact'),
            ('Which callers depend on this?', 'assess-impact'),
            ('assess-change-impact', 'assess-impact'),
            ('What worked after launch?', 'learn-release'),
            ('postlaunch feedback', 'learn-release'),
            ('learn-after-launch', 'learn-release'),
            ('Two reviewers disagree about the trust boundary.', 'resolve-review-conflict'),
            ('Maintain this draft PR', 'maintain-pr'),
        ]
        for (query, expected), actual in zip(cases, search_routes([q for q, _ in cases]), strict=True):
            with self.subTest(query=query):
                self.assertTrue(actual, 'No route found')
                self.assertEqual(expected, actual[0])

    def test_new_journey_requests_preserve_their_read_only_authority(self) -> None:
        routes = {r['id']: r for r in current_catalog()['routes']}
        expected = {
            'prepare-review': ('request-review', 'Return the packet here', 'assign reviewers'),
            'resolve-feedback': ('address-review', 'Return a findings ledger and draft responses here', 'resolve threads'),
            'assess-impact': ('assess-change-impact', 'Confirmed, Possible or Cleared', 'run jobs'),
            'learn-release': ('learn-after-launch', 'observed outcomes', 'message users'),
        }
        for identity, (skill, output, forbidden_action) in expected.items():
            with self.subTest(route=identity):
                route = routes[identity]
                self.assertEqual(skill, route['primary_skill'])
                self.assertEqual(['assess'], [mode['id'] for mode in route['modes']])
                mode = route['modes'][0]
                self.assertEqual(skill, mode['command_skill'])
                self.assertIn('Read-only', mode['scope'])
                for client, prompt in mode['prompts'].items():
                    with self.subTest(route=identity, client=client):
                        self.assertIn(output, prompt)
                        self.assertIn('Do not edit, run tests or builds', prompt)
                        boundary = prompt[prompt.index('Do not edit, run tests or builds'):]
                        self.assertIn(forbidden_action, boundary)
                        self.assertIn('Do not install skills, change billing, run paid evaluations, merge, deploy, or release.', prompt)
                        if client in ('antigravity', 'chatgpt', 'claude-web'):
                            self.assertTrue(prompt.startswith('In [REPOSITORY]'))

    def test_unknown_query_is_not_a_confident_match(self) -> None:
        self.assertEqual([[], [], []], search_routes([
            'purple marmalade spaceship',
            'There is a reviewer waiting elsewhere.',
            'I already checked something else.',
        ]))

    def test_inflected_and_modifier_queries_find_the_intended_route(self) -> None:
        self.assert_first_routes({
            'Compare smaller module interfaces': 'refactor',
            'Determine whether rerunning a job duplicates writes': 'review-data-replay',
            'Compare smaller interfaces': 'refactor',
            'Compare module boundary': 'refactor',
            'Review retries in this pipeline': 'review-data-replay',
            'Look over these patches before I submit them': 'review',
            'Plan these API migrations': 'plan',
            'Plan migrations for this API': 'plan',
            'Extract helpers from this module': 'refactor',
            'Upgrade dependencies safely': 'upgrade-dependency',
            'Explain these codebases': 'understand',
            'Trace requests through the cache': 'understand',
            'Why are these SQL queries so slow?': 'diagnose-data-query',
            'Fix these failing tests': 'diagnose',
            'Verify completion claims': 'verify',
            'Review this pull request': 'review',
            'Diagnose a failing build': 'diagnose',
            'This test only fail in parallel': 'diagnose-nondeterminism',
        })
        # Morphological and modifier matching must keep near-miss exclusions empty.
        self.assertEqual([[], [], []], search_routes([
            'fix the request flow',
            'trace the failing request in production',
            'Find the first constrained resource under this representative load and estimate headroom with assumptions.',
        ]))

    def test_explicit_skill_selector_matrix_precedes_neighboring_tasks(self) -> None:
        catalog = current_catalog()
        skills_by_id = {skill['id']: skill for skill in catalog['skills']}
        owner_skills: list[str] = []
        for route in catalog['routes']:
            for skill_id in [route['primary_skill'], *(m.get('command_skill') for m in route['modes'])]:
                if isinstance(skill_id, str) and skill_id not in owner_skills:
                    owner_skills.append(skill_id)
        self.assertEqual(18, len(owner_skills))

        cases: list[tuple[str, set[str], str]] = []
        for skill_id in owner_skills:
            skill = skills_by_id[skill_id]
            owners = {
                route['id'] for route in catalog['routes']
                if route['primary_skill'] == skill_id
                or any(mode.get('command_skill') == skill_id for mode in route['modes'])
            }
            prefixes = [
                f'Use {skill_id} to',
                f'Please use `{skill_id}` to',
                f"${skill['pack']}:{skill_id}",
                f"/{skill['pack']}:{skill_id}",
                *(f'Invoke {old_name} to' for old_name in skill['historical_names']),
            ]
            for other in catalog['routes']:
                if other['id'] in owners:
                    continue
                embedded_task = other['task_phrases'][0]
                for prefix in prefixes:
                    cases.append((f'{prefix} {embedded_task}', owners, other['id']))

        # 18 owner skills x selector syntaxes (88 total) x every non-owner route's first task_phrase.
        self.assertEqual(1803, len(cases))
        results = search_routes([query for query, _, _ in cases], catalog)
        for (query, owners, embedded_route), found in zip(cases, results, strict=True):
            with self.subTest(query=query):
                self.assertTrue(found, query)
                self.assertLessEqual(set(found), owners, f'{query} -> {found}')
                self.assertNotIn(embedded_route, found, query)
