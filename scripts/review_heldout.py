#!/usr/bin/env python3
"""Check, build, and decide the held-out code review trial.

Everything here is offline. Building a review input reads a local clone of the
upstream project that the operator made. It never fetches, installs, or runs
anything from that clone, and this script never calls a model.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any

from review_comparison import ARMS, load_manifest, sha256_bytes

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / 'evals' / 'review-heldout-v1'
BASELINE, STRUCTURED, SKILL = ARMS
COMPARISON = (STRUCTURED, SKILL)
ALPHA = 0.05
WIN_MARGIN = 0.5
MINIMUM_CASES = 10
CEILING = 0.9
COMMIT = re.compile(r'[0-9a-f]{40}\Z')

# Pin every git choice that can change the bytes of a diff or a checkout.
GIT_CONFIG = (
    '-c', 'core.quotepath=false',
    '-c', 'core.autocrlf=false',
    '-c', 'core.eol=lf',
    '-c', 'core.symlinks=false',
    '-c', f'core.attributesfile={os.devnull}',
    '-c', 'apply.whitespace=nowarn',
)
DIFF_OPTIONS = (
    '--no-color', '--no-ext-diff', '--no-textconv', '--no-renames', '--no-relative',
    '--full-index', '--diff-algorithm=myers', '--indent-heuristic', '--unified=3',
    '--inter-hunk-context=0', '--src-prefix=a/', '--dst-prefix=b/',
)


def load_study(study: Path = STUDY) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((study / 'study.json').read_text(encoding='ascii'))
    return data


def variants(case: dict[str, Any]) -> tuple[str, ...]:
    return ('complete', 'incomplete') if case.get('omitted_path') else ('complete',)


def sign_p(wins: int, changed: int) -> float:
    """Exact one-sided sign test: chance of at least `wins` heads in `changed` tosses."""
    if changed == 0:
        return 1.0
    total = sum(math.comb(changed, k) for k in range(wins, changed + 1))
    return float(total) / float(2 ** changed)


def minimum_wins(losses: int, cases: int) -> int | None:
    for wins in range(1, cases - losses + 1):
        if sign_p(wins, wins + losses) <= ALPHA:
            return wins
    return None


def planned_runs(study: dict[str, Any]) -> int:
    inputs = sum(len(variants(case)) for case in study['cases'])
    return inputs * sum(int(arm['repetitions']) for arm in study['arms'].values())


def _git(clone: Path, *args: str, index: Path | None = None, data: bytes | None = None) -> bytes:
    env = {key: value for key, value in os.environ.items()
           if key not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_EXTERNAL_DIFF', 'GIT_DIFF_OPTS')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    if index is not None:
        env['GIT_INDEX_FILE'] = str(index)
    result = subprocess.run(
        ['git', '-C', str(clone), *GIT_CONFIG, *args], input=data, capture_output=True, env=env
    )
    if result.returncode:
        raise ValueError(f'git {args[0]} failed: {result.stderr.decode("utf-8", "replace").strip()}')
    return result.stdout


def build_patch(case: dict[str, Any], variant: str, clone: Path) -> bytes:
    """Render CHANGE.diff. The file list is the same for both halves of a pair."""
    if variant not in variants(case):
        raise ValueError(f'{case["id"]} has no {variant} variant')
    base, head = case['base'], case['head']
    left_out = list(case.get('exclude', []))
    skipped = left_out + ([case['omitted_path']] if variant == 'incomplete' else [])
    pathspec = ['.'] + [f':(exclude){path}' for path in left_out]
    numstat = _git(clone, 'diff', '--numstat', '--no-renames', base, head, '--', *pathspec)
    lines = [
        f'Comparison: base {base[:12]} to head {head[:12]}',
        'Changed files (lines added, lines removed):',
    ]
    for row in numstat.decode('utf-8').splitlines():
        added, removed, path = row.split('\t', 2)
        lines.append(f'  {path} | +{added} -{removed}')
    if left_out:
        lines.append('Generated files left out on purpose: ' + ', '.join(left_out))
    body = _git(
        clone, 'diff', *DIFF_OPTIONS, base, head, '--',
        '.', *[f':(exclude){path}' for path in skipped],
    )
    if not body:
        raise ValueError(f'{case["id"]}: empty comparison')
    return ('\n'.join(lines) + '\n\n').encode('utf-8') + body


def materialize(case: dict[str, Any], variant: str, clone: Path, out: Path, study: Path = STUDY) -> str:
    """Write the head tree, REQUIREMENT.md, and a CHANGE.diff that applies to it."""
    if out.exists() and any(out.iterdir()):
        raise ValueError(f'output folder is not empty: {out}')
    patch = build_patch(case, variant, clone)
    digest = sha256_bytes(patch)
    recorded = case.get('patch_sha256', {}).get(variant)
    if recorded is not None and digest != recorded:
        raise ValueError(f'{case["id"]} {variant}: patch differs from the registration (git version?)')
    requirement = (study / 'requirements' / f'{case["id"]}.md').read_bytes()
    with tempfile.TemporaryDirectory() as scratch:
        index = Path(scratch) / 'index'
        _git(clone, 'read-tree', case['base'], index=index)
        _git(clone, 'apply', '--cached', '--check', '-', index=index, data=patch)
        _git(clone, 'read-tree', case['head'], index=index)
        _git(clone, 'apply', '--cached', '--check', '--reverse', '-', index=index, data=patch)
        out.mkdir(parents=True, exist_ok=True)
        _git(clone, 'checkout-index', '--all', f'--prefix={out.resolve()}{os.sep}', index=index)
    if variant == 'incomplete':
        (out / case['omitted_path']).unlink()
    for name, payload in (('REQUIREMENT.md', requirement), ('CHANGE.diff', patch)):
        target = out / name
        if target.exists() or target.is_symlink():
            raise ValueError(f'the project already has a {name}')
        target.write_bytes(payload)
    return digest


def _check_case(case: dict[str, Any], study: Path) -> list[str]:
    case_id = case['id']
    errors = [f'{case_id}: {field} is not a full commit hash'
              for field in ('base', 'head') if not COMMIT.match(str(case.get(field, '')))]
    if case.get('base') == case.get('head'):
        errors.append(f'{case_id}: base and head are the same')
    if case.get('kind') not in ('defect', 'clean'):
        errors.append(f'{case_id}: kind must be defect or clean')
    for folder, suffix, field in (('requirements', 'md', 'requirement_sha256'), ('keys', 'json', 'key_sha256')):
        path = study / folder / f'{case_id}.{suffix}'
        if not path.is_file():
            errors.append(f'{case_id}: missing {folder} file')
        elif sha256_bytes(path.read_bytes()) != case.get(field):
            errors.append(f'{case_id}: {field} drift')
    key_path = study / 'keys' / f'{case_id}.json'
    if key_path.is_file():
        key = json.loads(key_path.read_text(encoding='ascii'))
        if key.get('case_id') != case_id or key.get('kind') != case.get('kind'):
            errors.append(f'{case_id}: key does not match the case')
        if key.get('incomplete', {}).get('omitted_path') != case.get('omitted_path'):
            errors.append(f'{case_id}: key and case disagree about the omitted file')
        if not key.get('required_judgment') or not key.get('false_leads'):
            errors.append(f'{case_id}: key needs a required judgment and a false lead')
    if set(case.get('patch_sha256', {})) != set(variants(case)):
        errors.append(f'{case_id}: patch_sha256 must cover each variant')
    return errors


def check_registration(study: Path = STUDY) -> list[str]:
    try:
        data = load_study(study)
        errors: list[str] = []
        if data.get('format_version') != 1:
            errors.append('format_version must be 1')
        if data.get('status') != 'draft_not_run' or data.get('execution_authorized') is not False:
            errors.append('a draft registration cannot authorize a run')
        arms = data['arms']
        v1 = load_manifest()['arm_prompts']
        if tuple(arms) != ARMS:
            errors.append('the three arms must match the first review comparison')
        for name in (BASELINE, STRUCTURED):
            if arms[name]['prompt'] != v1[name]:
                errors.append(f'{name}: prompt differs from the first review comparison')
        skill_prompt = arms[SKILL]['prompt']
        if not skill_prompt.endswith(v1[STRUCTURED]) or data['skill']['name'] not in skill_prompt:
            errors.append(f'{SKILL}: prompt must load the skill and then use the structured request')
        for name in ('rubric.md', 'calibration.json'):
            if sha256_bytes((study / name).read_bytes()) != data['grading_files_sha256'][name]:
                errors.append(f'{name} changed after it was registered')
        cases = data['cases']
        ids = [case['id'] for case in cases]
        if len(ids) != len(set(ids)) or len(ids) < MINIMUM_CASES:
            errors.append(f'need at least {MINIMUM_CASES} cases with unique ids')
        for case in cases:
            errors.extend(_check_case(case, study))
        for folder in ('requirements', 'keys'):
            for path in sorted((study / folder).iterdir()):
                if path.stem not in ids:
                    errors.append(f'undeclared file: {folder}/{path.name}')
        if {case['kind'] for case in cases if case.get('omitted_path')} != {'defect', 'clean'}:
            errors.append('paired cases must include both a defect and a clean change')
        if data['planned_runs'] != planned_runs(data):
            errors.append(f'planned_runs should be {planned_runs(data)}')
        budget = data['budget_usd']
        if budget['total'] != budget['cost_calibration'] + budget['wave']:
            errors.append('budget total does not add up')
        rule = data['decision_rule']
        if (rule['alpha'], rule['win_margin'], rule['minimum_cases']) != (ALPHA, WIN_MARGIN, MINIMUM_CASES):
            errors.append('decision rule constants differ from the code that applies them')
        expected = {str(n): minimum_wins(n, len(cases)) for n in range(len(cases))}
        if rule['minimum_wins_by_losses'] != {k: v for k, v in expected.items() if v is not None}:
            errors.append(f'minimum_wins_by_losses should be {expected}')
        return errors
    except (KeyError, TypeError, OSError, ValueError) as error:
        return [f'held-out registration is unreadable: {error!r}']


def _passed(labels: list[dict[str, bool]]) -> tuple[bool, bool]:
    """Return (pass, critical error). Each needs every grader to say so."""
    judged = all(label['J'] for label in labels)
    critical = all(label['E'] for label in labels)
    return judged and not critical, critical


def _outcome(
    cases: list[dict[str, Any]], runs: dict[tuple[str, str, str, int], list[dict[str, bool]]],
    repetitions: int,
) -> dict[str, Any]:
    wins = losses = ties = 0
    errors = dict.fromkeys(COMPARISON, 0)
    rates = dict.fromkeys(COMPARISON, 0.0)
    for case in cases:
        score: dict[str, float] = {}
        for arm in COMPARISON:
            per_input = []
            for variant in variants(case):
                results = [_passed(runs[(case['id'], variant, arm, n)]) for n in range(1, repetitions + 1)]
                per_input.append(sum(ok for ok, _ in results) / repetitions)
                errors[arm] += sum(critical for _, critical in results)
            score[arm] = sum(per_input) / len(per_input)
            rates[arm] += score[arm] / len(cases)
        difference = score[SKILL] - score[STRUCTURED]
        if difference >= WIN_MARGIN - 1e-9:
            wins += 1
        elif difference <= -WIN_MARGIN + 1e-9:
            losses += 1
        else:
            ties += 1
    p_adds, p_hurts = sign_p(wins, wins + losses), sign_p(losses, wins + losses)
    verdict = 'not_shown'
    if p_adds <= ALPHA and errors[SKILL] <= errors[STRUCTURED]:
        verdict = 'adds'
    elif p_hurts <= ALPHA and errors[SKILL] >= errors[STRUCTURED]:
        verdict = 'hurts'
    return {
        'verdict': verdict, 'wins': wins, 'losses': losses, 'ties': ties,
        'p_adds': p_adds, 'p_hurts': p_hurts, 'critical_errors': errors,
        'pass_rates': rates, 'ceiling': rates[STRUCTURED] >= CEILING,
    }


def decide(study: dict[str, Any], results: dict[str, Any]) -> dict[str, Any]:
    """Apply the registered rule to graded runs.

    `results` holds `runs` (case, variant, arm, round, `final` and `before`
    labels, one J and E per grader) and `disputed` case ids.
    """
    disputed = set(results.get('disputed', []))
    cases = [case for case in study['cases'] if case['id'] not in disputed]
    if len(cases) < MINIMUM_CASES:
        return {'verdict': 'no_decision', 'reason': 'too few cases left after disputed keys'}
    repetitions = int(study['arms'][STRUCTURED]['repetitions'])
    by_source: dict[str, dict[tuple[str, str, str, int], list[dict[str, bool]]]] = {
        'final': {}, 'first_grader': {}, 'second_grader': {},
    }
    for run in results['runs']:
        key = (run['case'], run['variant'], run['arm'], run['round'])
        if key in by_source['final']:
            return {'verdict': 'no_decision', 'reason': f'duplicate run: {key}'}
        if len(run['final']) != 2 or len(run['before']) != 2:
            return {'verdict': 'no_decision', 'reason': f'run needs two graders: {key}'}
        by_source['final'][key] = run['final']
        by_source['first_grader'][key] = run['before'][:1]
        by_source['second_grader'][key] = run['before'][1:]
    missing = [
        (case['id'], variant, arm, n)
        for case in cases for variant in variants(case) for arm in COMPARISON
        for n in range(1, repetitions + 1)
        if (case['id'], variant, arm, n) not in by_source['final']
    ]
    if missing:
        return {'verdict': 'no_decision', 'reason': f'{len(missing)} comparison runs missing'}
    outcome = _outcome(cases, by_source['final'], repetitions)
    alone = {name: _outcome(cases, by_source[name], repetitions)['verdict']
             for name in ('first_grader', 'second_grader')}
    outcome['single_grader_verdicts'] = alone
    outcome['fragile'] = any(verdict != outcome['verdict'] for verdict in alone.values())
    outcome['disputed'] = sorted(disputed)
    return outcome


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='Check the registration')
    group.add_argument('--materialize', metavar='CASE_ID', help='Build one review input')
    group.add_argument('--verify-clones', metavar='DIR', help='Build every input from DIR/<project> clones')
    group.add_argument('--decide', metavar='RESULTS_JSON', help='Apply the decision rule to graded runs')
    parser.add_argument('--variant', choices=('complete', 'incomplete'), default='complete')
    parser.add_argument('--clone', type=Path, help='Local clone for --materialize')
    parser.add_argument('--out', type=Path, help='Empty output folder for --materialize')
    args = parser.parse_args()

    if args.check:
        errors = check_registration()
        if errors:
            print('\n'.join(errors))
            return 1
        print('Held-out review registration passed.')
        return 0
    study = load_study()
    if args.decide:
        results = json.loads(Path(args.decide).read_text(encoding='utf-8'))
        print(json.dumps(decide(study, results), indent=2))
        return 0
    cases = {case['id']: case for case in study['cases']}
    if args.materialize:
        if args.materialize not in cases or args.clone is None or args.out is None:
            parser.error('--materialize needs a known case id, --clone, and --out')
        print(materialize(cases[args.materialize], args.variant, args.clone, args.out))
        return 0
    for case_id, case in cases.items():
        clone = Path(args.verify_clones) / case['repository'].split('/')[-1]
        for variant in variants(case):
            with tempfile.TemporaryDirectory() as scratch:
                materialize(case, variant, clone, Path(scratch) / 'view')
            print(f'{case_id} {variant}: ok')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
