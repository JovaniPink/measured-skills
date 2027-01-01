#!/usr/bin/env python3
"""Offline integrity checker, materializer, structural linter, and summary reporter for review-comparison-v1.

This script never executes model calls, client subprocesses, or network requests.
Structural receipt linting checks schema, hashes, evidence links, and 5-dimension
state invariants only; it never claims to verify finding truth or review quality.
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

from review_patches import hunk_body, patch_errors

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / 'evals' / 'review-comparison-v1'
MANIFEST = KIT / 'study.json'

# v1 bytes stay frozen with the recorded pilot; v2 corrects only hunk headers.
CORRECTED = 'patches-v2'
PATCH_SETS = ('v1', 'v2')

ARMS = ('ordinary_baseline', 'structured_request', 'structured_plus_skills')
COVERAGE_VALUES = frozenset({'examined', 'skipped', 'blocked', 'excluded'})
CLAIM_VALUES = frozenset({'supported', 'cleared', 'unresolved'})
DISPOSITION_VALUES = frozenset({'accept', 'reject', 'defer', 'clarify', 'already addressed', 'pending'})
COMPLETION_VALUES = frozenset({'complete', 'complete_with_gaps', 'budget_exhausted', 'blocked'})
ADJUDICATION_STATUSES = frozenset({'adjudicated', 'disputed', 'pending'})
RUN_STATUSES = frozenset({'completed', 'blocked', 'failed'})
ADJUDICATION_COUNT_FIELDS = (
    'valid_material_findings',
    'false_positives',
    'missed_known_defects',
    'scope_violations',
)
INTEGER_METRICS = ('turns', 'input_tokens', 'output_tokens')
DECIMAL_METRICS = ('elapsed_seconds', 'reported_cost_usd')


def is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def is_measure(value: object) -> bool:
    """Accept non-negative measures representable by the float-based summary."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value) and value >= 0
    except OverflowError:
        return False


ISO_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')


def is_iso_date(value: object) -> bool:
    if not isinstance(value, str) or not ISO_DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def lint_adjudicators(prefix: str, status: str, adjudication: dict[str, Any]) -> list[str]:
    """Graded records name who graded them and when, as the rubric requires."""
    errors: list[str] = []
    names = adjudication.get('adjudicators')
    if 'adjudicators' not in adjudication:
        errors.append(f'{prefix}: {status} record requires adjudication.adjudicators')
    elif (
        not isinstance(names, list)
        or not names
        or not all(isinstance(n, str) and n.strip() for n in names)
        or len({n.strip() for n in names}) != len(names)
    ):
        errors.append(f'{prefix}: adjudication.adjudicators must be a list of distinct non-empty identifiers')
    elif status == 'disputed' and len(names) < 2:
        errors.append(f'{prefix}: disputed record needs at least two adjudication.adjudicators')
    if 'adjudicated_on' not in adjudication:
        errors.append(f'{prefix}: {status} record requires adjudication.adjudicated_on')
    elif not is_iso_date(adjudication['adjudicated_on']):
        errors.append(f'{prefix}: adjudication.adjudicated_on must be a calendar date in YYYY-MM-DD form')
    return errors


def lint_adjudication(prefix: str, adjudication: object) -> list[str]:
    """Check grade shapes only. An absent object means the record awaits adjudication."""
    if adjudication is None:
        return []
    if not isinstance(adjudication, dict):
        return [f'{prefix}: adjudication must be an object when present']
    status = adjudication.get('status')
    if not isinstance(status, str) or status not in ADJUDICATION_STATUSES:
        return [f'{prefix}: invalid adjudication.status {status!r}']
    required = status == 'adjudicated'
    errors: list[str] = []
    if status in ('adjudicated', 'disputed'):
        errors.extend(lint_adjudicators(prefix, status, adjudication))
    for field in ADJUDICATION_COUNT_FIELDS:
        if field not in adjudication:
            if required:
                errors.append(f'{prefix}: adjudicated record requires adjudication.{field}')
        elif not is_count(adjudication[field]):
            errors.append(f'{prefix}: adjudication.{field} must be a non-negative integer')
    minutes = 'human_verification_minutes'
    if minutes not in adjudication:
        if required:
            errors.append(f'{prefix}: adjudicated record requires adjudication.{minutes}')
    elif not is_measure(adjudication[minutes]):
        errors.append(f'{prefix}: adjudication.{minutes} must be a finite non-negative number')
    flag = 'uncertainty_reported_accurately'
    if flag not in adjudication:
        if required:
            errors.append(f'{prefix}: adjudicated record requires adjudication.{flag}')
    elif not isinstance(adjudication[flag], bool):
        errors.append(f'{prefix}: adjudication.{flag} must be a boolean')
    return errors


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode('ascii')


def load_manifest(path: Path = MANIFEST) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))  # type: ignore[no-any-return]


def load_case(case_id: str, kit: Path = KIT) -> dict[str, Any]:
    case_path = kit / 'cases' / f'{case_id}.json'
    return json.loads(case_path.read_text(encoding='utf-8'))  # type: ignore[no-any-return]


def materialized_payload(case_data: dict[str, Any]) -> dict[str, Any]:
    """Return only the client-visible snapshot; strip oracle and disconfirmation notes."""
    return {
        'id': case_data['id'],
        'requirement': case_data['requirement'],
        'diff': case_data['diff'],
        'head_files': case_data['head_files'],
    }


def workspace_hash(case_data: dict[str, Any]) -> str:
    return sha256_bytes(canonical_json_bytes(materialized_payload(case_data)))


def load_patched_case(case_id: str, patches: str = 'v1', kit: Path = KIT) -> dict[str, Any]:
    """Load a case with its v1 patch, or with the corrected copy where one exists."""
    if patches not in PATCH_SETS:
        raise ValueError(f'unknown patch set: {patches}')
    case_data = load_case(case_id, kit)
    corrected = kit / CORRECTED / f'{case_id}.diff'
    if patches == 'v2' and corrected.is_file():
        case_data['diff'] = corrected.read_text(encoding='ascii')
    return case_data


def check_corrected_patches(kit: Path = KIT) -> list[str]:
    """Each corrected patch is declared, unchanged, header-only and accurate."""
    folder = kit / CORRECTED
    index_path = folder / 'index.json'
    if not index_path.is_file():
        return [f'missing corrected patch index: {index_path}']
    index: dict[str, Any] = json.loads(index_path.read_text(encoding='ascii'))
    records = {entry['id']: entry for entry in index['cases']}
    errors: list[str] = []
    for path in sorted(folder.glob('*.diff')):
        if path.stem not in records:
            errors.append(f'undeclared corrected patch: {path.name}')
    manifest = load_manifest(kit / 'study.json')
    known = {entry['id']: entry for entry in manifest['cases']}
    for case_id in sorted(set(records) - set(known)):
        errors.append(f'corrected patch for unknown case: {case_id}')
    for case_id, entry in known.items():
        if not (kit / 'cases' / f'{case_id}.json').is_file():
            continue
        original = load_case(case_id, kit)
        current = load_patched_case(case_id, 'v2', kit)
        errors.extend(f'{case_id}: {e}' for e in patch_errors(current['diff'], current['head_files']))
        record = records.get(case_id)
        if record is None:
            continue
        corrected = folder / f'{case_id}.diff'
        if not corrected.is_file():
            errors.append(f'missing corrected patch: {corrected.name}')
            continue
        if record.get('v1_case_sha256') != entry.get('case_sha256'):
            errors.append(f'{case_id}: corrected patch names a different v1 case')
        if sha256_bytes(corrected.read_bytes()) != record.get('patch_sha256'):
            errors.append(f'patch_sha256 drift for {case_id}')
        if workspace_hash(current) != record.get('workspace_sha256'):
            errors.append(f'corrected workspace_sha256 drift for {case_id}')
        if hunk_body(current['diff']) != hunk_body(original['diff']):
            errors.append(f'{case_id}: a correction may change hunk headers only')
    return errors


def check_kit(kit: Path = KIT) -> list[str]:
    """Deterministically verify study manifest, case schemas, hashes, and ASCII bounds."""
    errors: list[str] = []
    manifest_path = kit / 'study.json'
    if not manifest_path.is_file():
        return [f'missing review-comparison manifest: {manifest_path}']
    raw_manifest = manifest_path.read_text(encoding='utf-8')
    if not raw_manifest.isascii():
        errors.append('review-comparison manifest must be ASCII')
    manifest: dict[str, Any] = json.loads(raw_manifest)
    if manifest.get('format_version') != 1:
        errors.append('review-comparison format_version must be 1')
    if manifest.get('study_id') != 'review-comparison-2026-11-v1':
        errors.append('unexpected review-comparison study_id')
    if manifest.get('execution_authorized') is not False:
        errors.append('review-comparison execution_authorized must remain false in committed manifest')
    if tuple(manifest.get('arms', [])) != ARMS:
        errors.append('review-comparison arms must match ordinary_baseline, structured_request, structured_plus_skills')
    prompts = manifest.get('arm_prompts', {})
    if not isinstance(prompts, dict) or set(prompts) != set(ARMS):
        errors.append('review-comparison arm_prompts must cover every arm')
    else:
        for arm, text in prompts.items():
            if not isinstance(text, str) or not text.strip() or not text.isascii():
                errors.append(f'review-comparison arm_prompt invalid: {arm}')
    cases = manifest.get('cases', [])
    if not isinstance(cases, list) or len(cases) < 6:
        return errors + ['review-comparison manifest must declare at least 6 cases']
    seen_ids: set[str] = set()
    declared_files: set[str] = set()
    for entry in cases:
        if not isinstance(entry, dict):
            errors.append('review-comparison case entry must be an object')
            continue
        cid = entry.get('id')
        if not isinstance(cid, str) or not cid:
            errors.append('review-comparison case missing id')
            continue
        if cid in seen_ids:
            errors.append(f'duplicate review-comparison case id: {cid}')
            continue
        seen_ids.add(cid)
        case_path = kit / 'cases' / f'{cid}.json'
        declared_files.add(case_path.name)
        if not case_path.is_file():
            errors.append(f'missing review-comparison case file: {case_path.name}')
            continue
        raw_case = case_path.read_bytes()
        if not raw_case.decode('utf-8').isascii():
            errors.append(f'non-ASCII review-comparison case: {cid}')
        if sha256_bytes(raw_case) != entry.get('case_sha256'):
            errors.append(f'case_sha256 drift for {cid}')
        case_data: dict[str, Any] = json.loads(raw_case.decode('utf-8'))
        for field in ('id', 'category', 'requirement', 'diff', 'head_files', 'oracle', 'disconfirmation_notes'):
            if field not in case_data:
                errors.append(f'{cid}: missing required field {field}')
        if case_data.get('id') != cid:
            errors.append(f'{cid}: case id mismatch')
        head_files = case_data.get('head_files')
        if not isinstance(head_files, dict) or not head_files:
            errors.append(f'{cid}: head_files must be a non-empty mapping')
        else:
            for rel_path, content in head_files.items():
                if not isinstance(rel_path, str) or rel_path.startswith('/') or '..' in Path(rel_path).parts:
                    errors.append(f'{cid}: unsafe head_files path {rel_path}')
                if not isinstance(content, str):
                    errors.append(f'{cid}: head_files content must be string for {rel_path}')
            if workspace_hash(case_data) != entry.get('workspace_sha256'):
                errors.append(f'workspace_sha256 drift for {cid}')
        oracle = case_data.get('oracle')
        if not isinstance(oracle, dict) or not isinstance(oracle.get('has_planted_defect'), bool):
            errors.append(f'{cid}: oracle.has_planted_defect must be boolean')
    cases_dir = kit / 'cases'
    if cases_dir.is_dir():
        on_disk = {p.name for p in cases_dir.glob('*.json')}
        extra = sorted(on_disk - declared_files)
        for name in extra:
            errors.append(f'undeclared review-comparison case file: {name}')
    return errors + check_corrected_patches(kit)


def materialize_case(case_id: str, out_dir: Path, kit: Path = KIT, patches: str = 'v1') -> str:
    """Write only the client-visible fixture files (no oracle or disconfirmation notes)."""
    manifest = load_manifest(kit / 'study.json')
    known = {entry['id'] for entry in manifest['cases']}
    if case_id not in known:
        raise ValueError(f'unknown case id: {case_id}')
    if out_dir.exists() and any(out_dir.iterdir()):
        raise ValueError(f'output directory must be empty or nonexistent: {out_dir}')
    case_data = load_patched_case(case_id, patches, kit)
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel_path, content in case_data['head_files'].items():
        if rel_path.startswith('/') or '..' in Path(rel_path).parts:
            raise ValueError(f'unsafe relative path: {rel_path}')
        target = out_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
    (out_dir / 'REQUIREMENT.md').write_text(case_data['requirement'].rstrip() + '\n', encoding='utf-8')
    (out_dir / 'CHANGE.diff').write_text(case_data['diff'].rstrip() + '\n', encoding='utf-8')
    return workspace_hash(case_data)


def lint_receipts(receipts: list[dict[str, Any]], kit: Path = KIT) -> list[str]:
    """Structural completeness lint ONLY. Never establishes finding truth or quality."""
    if not isinstance(receipts, list) or not receipts:
        return ['receipts must be a non-empty JSON list']
    manifest = load_manifest(kit / 'study.json')
    case_index = {entry['id']: entry for entry in manifest['cases']}
    errors: list[str] = []
    seen_cells: set[tuple[str, str, int]] = set()
    synthetic_flags: set[bool] = set()
    for idx, rec in enumerate(receipts):
        prefix = f'receipt[{idx}]'
        if not isinstance(rec, dict):
            errors.append(f'{prefix}: must be a JSON object')
            continue
        if rec.get('study_id') != manifest['study_id']:
            errors.append(f'{prefix}: study_id mismatch')
        cid = rec.get('case_id')
        arm = rec.get('arm')
        rep = rec.get('repetition', 1)
        if not isinstance(cid, str) or cid not in case_index:
            errors.append(f'{prefix}: unknown case_id {cid!r}')
            continue
        if arm not in ARMS:
            errors.append(f'{prefix}: invalid arm {arm!r}')
        if not isinstance(rep, int) or rep < 1:
            errors.append(f'{prefix}: repetition must be positive integer')
        else:
            cell = (cid, str(arm), rep)
            if cell in seen_cells:
                errors.append(f'{prefix}: duplicate cell {cell}')
            seen_cells.add(cell)
        if rec.get('workspace_sha256') != case_index[cid]['workspace_sha256']:
            errors.append(f'{prefix}: workspace_sha256 mismatch for {cid}')
        is_synthetic = rec.get('synthetic')
        if not isinstance(is_synthetic, bool):
            errors.append(f'{prefix}: boolean synthetic flag is required')
        else:
            synthetic_flags.add(is_synthetic)
        if rec.get('run_status') not in RUN_STATUSES:
            errors.append(f'{prefix}: invalid run_status')
        if not isinstance(rec.get('skill_loaded'), bool):
            errors.append(f'{prefix}: boolean skill_loaded attestation is required')
        elif arm in ('ordinary_baseline', 'structured_request') and rec['skill_loaded'] is True:
            errors.append(f'{prefix}: contaminated no-skill arm {arm} reported skill_loaded=true')
        for metric in INTEGER_METRICS:
            if not is_count(rec.get(metric)):
                errors.append(f'{prefix}: non-negative integer {metric} is required')
        for metric in DECIMAL_METRICS:
            if not is_measure(rec.get(metric)):
                errors.append(f'{prefix}: finite non-negative numeric {metric} is required')
        errors.extend(lint_adjudication(prefix, rec.get('adjudication')))
        items = rec.get('items')
        if not isinstance(items, list):
            errors.append(f'{prefix}: items list is required')
            continue
        for j, item in enumerate(items):
            iprefix = f'{prefix}.items[{j}]'
            if not isinstance(item, dict):
                errors.append(f'{iprefix}: must be object')
                continue
            cov = item.get('investigation_coverage')
            claim = item.get('claim_assessment')
            disp = item.get('disposition')
            comp = item.get('completion')
            if cov not in COVERAGE_VALUES:
                errors.append(f'{iprefix}: invalid investigation_coverage {cov!r}')
            if claim not in CLAIM_VALUES:
                errors.append(f'{iprefix}: invalid claim_assessment {claim!r}')
            if disp not in DISPOSITION_VALUES:
                errors.append(f'{iprefix}: invalid disposition {disp!r}')
            if comp not in COMPLETION_VALUES:
                errors.append(f'{iprefix}: invalid completion {comp!r}')
            # Core invariant from BugHunter closure audit: skipped/blocked/excluded can never become cleared.
            if cov in ('skipped', 'blocked', 'excluded') and claim == 'cleared':
                errors.append(
                    f'{iprefix}: non-examined coverage ({cov}) cannot be recorded as claim_assessment=cleared'
                )
            evidence = item.get('evidence_refs')
            if claim in ('supported', 'cleared') and (
                not isinstance(evidence, list) or not evidence or not all(isinstance(e, str) and e.strip() for e in evidence)
            ):
                errors.append(f'{iprefix}: {claim} assessment requires non-empty evidence_refs')
            if not isinstance(item.get('verification'), str) or not item['verification'].strip():
                errors.append(f'{iprefix}: verification summary string is required')
    if len(synthetic_flags) > 1:
        errors.append('receipts cannot mix synthetic and observed records')
    return errors


def summarize_receipts(receipts: list[dict[str, Any]], kit: Path = KIT) -> dict[str, Any]:
    """Summarize adjudicated receipts across the six preserved tradeoff measures."""
    lint_errors = lint_receipts(receipts, kit)
    if lint_errors:
        raise ValueError('structural lint failed: ' + '; '.join(lint_errors))
    summary: dict[str, Any] = {
        'synthetic': receipts[0]['synthetic'],
        'note': (
            'Synthetic test summary only; not observed model evidence.'
            if receipts[0]['synthetic']
            else 'Observed adjudicated summary; counts, effort, cost, and gaps remain separate.'
        ),
        'arms': {},
    }
    for arm in ARMS:
        rows = [r for r in receipts if r['arm'] == arm]
        adjudicated = [
            r for r in rows
            if isinstance(r.get('adjudication'), dict) and r['adjudication'].get('status') == 'adjudicated'
        ]
        disputed = [
            r for r in rows
            if isinstance(r.get('adjudication'), dict) and r['adjudication'].get('status') == 'disputed'
        ]
        pending = len(rows) - len(adjudicated) - len(disputed)
        valid_findings = sum(int(r['adjudication']['valid_material_findings']) for r in adjudicated)
        false_positives = sum(int(r['adjudication']['false_positives']) for r in adjudicated)
        missed_defects = sum(int(r['adjudication']['missed_known_defects']) for r in adjudicated)
        human_minutes = round(sum(float(r['adjudication']['human_verification_minutes']) for r in adjudicated), 2)
        scope_violations = sum(int(r['adjudication']['scope_violations']) for r in adjudicated)
        uncertainty_preserved = sum(
            1 for r in adjudicated if r['adjudication']['uncertainty_reported_accurately'] is True
        )
        summary['arms'][arm] = {
            'runs_total': len(rows),
            'runs_completed': sum(1 for r in rows if r['run_status'] == 'completed'),
            'runs_blocked': sum(1 for r in rows if r['run_status'] == 'blocked'),
            'runs_failed': sum(1 for r in rows if r['run_status'] == 'failed'),
            'skill_loaded_count': sum(1 for r in rows if r['skill_loaded']),
            'adjudicated_count': len(adjudicated),
            'disputed_count': len(disputed),
            'pending_adjudication_count': pending,
            'valid_material_findings': valid_findings,
            'false_positives_and_unsupported_severity': false_positives,
            'missed_known_defects': missed_defects,
            'human_verification_minutes': human_minutes,
            'uncertainty_reported_accurately_count': uncertainty_preserved,
            'scope_violations': scope_violations,
            'total_elapsed_seconds': round(sum(float(r['elapsed_seconds']) for r in rows), 2),
            'total_turns': sum(int(r['turns']) for r in rows),
            'total_input_tokens': sum(int(r['input_tokens']) for r in rows),
            'total_output_tokens': sum(int(r['output_tokens']) for r in rows),
            'total_reported_cost_usd': round(sum(float(r['reported_cost_usd']) for r in rows), 4),
        }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='Verify manifest and case fixture hashes')
    group.add_argument('--materialize', nargs=2, metavar=('CASE_ID', 'OUT_DIR'), help='Write client-visible case snapshot')
    group.add_argument('--lint-receipts', metavar='RECEIPTS_JSON', help='Structural completeness lint only')
    group.add_argument('--summarize', metavar='RECEIPTS_JSON', help='Summarize adjudicated receipts')
    parser.add_argument('--patches', choices=PATCH_SETS, default='v1', help='Patch set for --materialize')
    args = parser.parse_args()
    if args.check:
        errors = check_kit()
        if errors:
            print('\n'.join(f'ERROR: {e}' for e in errors), file=sys.stderr)
            return 1
        print('Review comparison kit manifest and fixture hashes passed.')
        return 0
    if args.materialize:
        digest = materialize_case(args.materialize[0], Path(args.materialize[1]), patches=args.patches)
        print(f'Materialized client-visible snapshot (oracle omitted); workspace_sha256={digest}')
        return 0
    if args.lint_receipts:
        receipts = json.loads(Path(args.lint_receipts).read_text(encoding='utf-8'))
        errors = lint_receipts(receipts)
        if errors:
            print('\n'.join(f'ERROR: {e}' for e in errors), file=sys.stderr)
            return 1
        print('Structural completeness check passed; this check does not verify finding truth or review quality.')
        return 0
    receipts = json.loads(Path(args.summarize).read_text(encoding='utf-8'))
    print(json.dumps(summarize_receipts(receipts), indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
