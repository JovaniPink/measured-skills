"""Deterministic, local-only discovery and one-to-one migration contracts."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import canonical_deltas

from cataloglib import ROOT, VERSION, read_skill_metadata

MIGRATION = 'catalog/migrations/0.18-to-0.19.json'
REGISTRY = 'catalog/workflows.json'
EXPORT = 'dist/discovery/catalog.json'
GENERATED_INDEX = 'skills/choose-workflow/references/workflow-index.md'


def encoded(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=True) + '\n').encode()


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def git(root: Path, *args: str) -> bytes:
    result = subprocess.run(['git', *args], cwd=root, capture_output=True, check=False)
    if result.returncode:
        raise ValueError('source revision is unavailable: ' + result.stderr.decode(errors='replace').strip())
    return result.stdout


def migration_errors(root: Path = ROOT, document: dict[str, Any] | None = None) -> list[str]:
    data = document if document is not None else json.loads((root / MIGRATION).read_text())
    errors: list[str] = []
    revision = data.get('source_revision', '')
    if not isinstance(revision, str) or re.fullmatch('[0-9a-f]{40}', revision) is None:
        return ['migration requires exact historical source revision']
    try:
        git(root, 'merge-base', '--is-ancestor', revision, 'HEAD')
        old = {r['skill']: r for r in json.loads(git(root, 'show', revision + ':catalog/skills.json'))['skills']}
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        return [str(error)]
    rows = data.get('entries', [])
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return ['migration entries must be records']
    if any(not isinstance(r.get(k), str) for r in rows for k in ('old_id', 'new_id')):
        return ['migration identifiers must be strings']
    before = [r.get('old_id') for r in rows]
    after = [r.get('new_id') for r in rows]
    if len(before) != len(set(before)) or len(after) != len(set(after)):
        errors.append('migration identifiers must be unique')
    if set(before) != set(old):
        errors.append('migration must preserve the entire historical inventory')
    current = {r['skill']: r for r in json.loads((root / 'catalog/skills.json').read_text())['skills']}
    additions = data.get('additions', [])
    if not isinstance(additions, list) or any(not isinstance(v, str) for v in additions) or len(additions) != len(set(additions)):
        return errors + ['migration additions must be unique strings']
    if set(after) & set(additions):
        errors.append('migration additions overlap existing capabilities')
    if set(after) | set(additions) != set(current):
        errors.append('migration destinations and additions must equal the current inventory')
    if data.get('installed_aliases') is not False:
        errors.append('historical names must not create installed alias skills')
    for row in rows:
        name, target = row.get('old_id'), row.get('new_id')
        if name not in old or target not in current:
            continue
        for key in ('invocation', 'risk_class'):
            if row.get(key) != old[name][key] or row.get(key) != current[target][key]:
                errors.append(f'{name}: migration must preserve authority ({key})')
        if row.get('old_pack') != old[name]['plugin'] or row.get('new_pack') != current[target]['plugin']:
            errors.append(f'{name}: incorrect pack mapping')
        if (root / 'skills' / str(name)).exists():
            errors.append(f'{name}: obsolete installed alias remains')
    return errors


def obsolete_message(names: list[str], root: Path = ROOT) -> str:
    data = json.loads((root / MIGRATION).read_text())
    replacements = {r['old_id']: r['new_id'] for r in data['entries']}
    changed = [f'{name} -> {replacements[name]}' for name in names if name in replacements]
    return 'Obsolete 0.18 identifier; use ' + ', '.join(changed) + '. See docs/migration-0.19.md.' if changed else ''


def input_errors(identity: str, fields: object, used: set[str]) -> list[str]:
    """Each route must describe exactly the placeholders its requests contain."""
    if not isinstance(fields, list) or not fields:
        return [f'{identity}: missing input fields']
    errors: list[str] = []
    tokens: list[str] = []
    for field in fields:
        if not isinstance(field, dict) or any(not isinstance(field.get(k), str) or not field[k].strip() or not field[k].isascii()
                                              for k in ('token', 'label', 'hint')):
            errors.append(f'{identity}: invalid input field')
            continue
        tokens.append(field['token'])
    if len(tokens) != len(set(tokens)):
        errors.append(f'{identity}: duplicate input field')
    if set(tokens) != used:
        errors.append(f'{identity}: input fields must match the placeholders used by its requests')
    return errors


def registry_errors(data: dict[str, Any], known: set[str]) -> list[str]:
    errors: list[str] = []
    if data.get('format_version') != 1 or data.get('catalog_version') != VERSION:
        errors.append('workflow registry version mismatch')
    routes = data.get('routes', [])
    if not isinstance(routes, list) or not routes:
        return errors + ['workflow routes are missing']
    ids: set[str] = set()
    client_records = data.get('clients', {})
    if not isinstance(client_records, dict) or set(client_records) != {'codex', 'claude', 'antigravity', 'chatgpt', 'claude-web'}:
        return errors + ['workflow clients are missing or invalid']
    clients = set(client_records)
    request_sentences: set[str] = set()
    task_phrases: set[str] = set()
    for row in routes:
        if not isinstance(row, dict):
            errors.append('invalid workflow record')
            continue
        identity = row.get('id', '')
        if not isinstance(identity, str) or re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', identity) is None or identity in ids:
            errors.append('invalid or duplicate workflow identity')
        if not isinstance(identity, str):
            continue
        ids.add(identity)
        for field in ('label', 'why', 'output_example'):
            if not isinstance(row.get(field), str) or not row[field].strip():
                errors.append(f'{identity}: missing {field}')
        for field in ('steps', 'required_inputs', 'search_phrases', 'optional_skills'):
            if not isinstance(row.get(field), list) or not all(isinstance(v, str) for v in row[field]):
                errors.append(f'{identity}: invalid {field}')
        if 'task_phrases' in row:
            phrases = row['task_phrases']
            if not isinstance(phrases, list) or not phrases:
                errors.append(f'{identity}: invalid task_phrases')
            else:
                for phrase in phrases:
                    # Mirror the chooser's case and punctuation normalization.
                    words = re.findall('[a-z0-9]+', phrase.lower()) if isinstance(phrase, str) else []
                    key = ' '.join(words)
                    if len(words) < 2 or not phrase.isascii() or key in task_phrases:
                        errors.append(f'{identity}: invalid or duplicate task_phrases entry {phrase!r}')
                    task_phrases.add(key)
        optional = row.get('optional_skills', [])
        if not isinstance(row.get('primary_skill'), str) or row['primary_skill'] not in known or not isinstance(optional, list) or any(not isinstance(v, str) or v not in known for v in optional):
            errors.append(f'{identity}: unknown skill selection')
        modes = row.get('modes', [])
        if not isinstance(modes, list) or not modes:
            errors.append(f'{identity}: missing action scope')
            continue
        mode_ids: set[str] = set()
        used_tokens: set[str] = set()
        for mode in modes:
            if not isinstance(mode, dict) or not isinstance(mode.get('id'), str) or not isinstance(mode.get('prompts'), dict):
                errors.append(f'{identity}: invalid mode record')
                continue
            allowed_modes = {'assess', 'repair', 'maintain', 'prepare'}
            if identity == 'review':
                allowed_modes.add('explain-scope')
            if mode.get('id') in mode_ids or mode.get('id') not in allowed_modes:
                errors.append(f'{identity}: invalid or duplicate mode')
            mode_ids.add(mode['id'])
            if set(mode.get('prompts', {})) != clients or not mode.get('scope'):
                errors.append(f'{identity}: incomplete client prompts or scope')
            command_skill = mode.get('command_skill')
            if command_skill is not None and (not isinstance(command_skill, str) or command_skill not in known):
                errors.append(f'{identity}: unknown native command skill')
            context_token = '[TASK]' if identity == 'draft-prompt' else '[REPOSITORY]'
            for prompt in mode.get('prompts', {}).values():
                if not isinstance(prompt, str) or context_token not in prompt or not prompt.isascii():
                    errors.append(f'{identity}: invalid portable prompt')
                if isinstance(prompt, str):
                    used_tokens.update(re.findall(r'\[([^\]]+)\]', prompt))
                    request_sentences.update(sentences(prompt))
        errors += input_errors(identity, row.get('inputs'), used_tokens)
    if data.get('default_route') not in ids:
        errors.append('default workflow is missing')
    labels = data.get('clients', {})
    notes = data.get('client_notes')
    if any(not isinstance(v, str) or not v.strip() or not v.isascii() for v in labels.values()):
        errors.append('client labels must be non-blank text')
    if not isinstance(notes, dict) or set(notes) != clients or any(not isinstance(v, str) or not v.strip() or not v.isascii() for v in notes.values()):
        errors.append('every client needs a note')
    limits = data.get('standard_limits')
    if not isinstance(limits, list) or not limits or len(limits) != len(set(map(str, limits))) or any(
            not isinstance(v, str) or not v.endswith('.') or not v.isascii() for v in limits):
        errors.append('standard limits must be unique whole sentences')
    else:
        errors += [f'standard limit is not used by any request: {v[:40]}' for v in limits if v not in request_sentences]
    stacks = data.get('stack_options', {})
    if not isinstance(stacks, dict) or any(not isinstance(v, dict) for v in stacks.values()):
        return errors + ['invalid stack options']
    for option in stacks.values():
        if option.get('skill') is not None and (not isinstance(option['skill'], str) or option['skill'] not in known):
            errors.append('unknown optional stack')
    return errors


def input_hashes(root: Path = ROOT) -> dict[str, str]:
    paths = [REGISTRY, MIGRATION, canonical_deltas.RECORD, 'scripts/canonical_deltas.py', 'catalog/skills.json', 'catalog/profiles.json', 'catalog/evidence.json',
             'catalog/compatibility.json', 'scripts/discovery.py', 'scripts/discovery-ui.js', 'scripts/discovery-search.js', 'scripts/cataloglib.py']
    paths += [p.relative_to(root).as_posix() for p in sorted((root / 'skills').rglob('*'))
              if p.is_file() and p.relative_to(root).as_posix() != GENERATED_INDEX]
    return {p: sha((root / p).read_bytes()) for p in sorted(paths)}


def route_skill_ids(route: dict[str, Any]) -> list[str]:
    """Include action entries when a user searches by current or historical name."""
    return sorted({route['primary_skill'], *route['optional_skills'],
                   *(mode['command_skill'] for mode in route['modes'] if mode.get('command_skill'))})


def ordinary_prompt(prompt: str, client: str) -> str:
    """Remove only the leading native selector; preserve the task and its authority."""
    prefix = {'codex': r'\$', 'claude': '/'}.get(client)
    if prefix is None:
        return prompt
    return re.sub(r'^' + prefix + r'[a-z0-9-]+:[a-z0-9-]+\s+', '', prompt, count=1)


def sentences(text: str) -> list[str]:
    """Split a request into sentences; every standing limit is one whole sentence."""
    return [part for part in re.split(r'(?<=\.)\s+', text.strip()) if part]


def request_parts(prompt: str, limits: list[str]) -> dict[str, Any]:
    """Separate the task wording from standing limits for display only.

    The full request remains the copied text. Only exact whole-sentence matches
    leave the task, so a task-specific limit is never hidden.
    """
    task: list[str] = []
    shown: list[str] = []
    for part in sentences(prompt):
        (shown if part in limits else task).append(part)
    return {'task': ' '.join(task), 'limits': shown}


def action_facts(data: dict[str, Any], route: dict[str, Any], mode: dict[str, Any]) -> dict[str, Any]:
    """Structured facts behind the action sentence; never infer installation."""
    entry = next(s for s in data['skills'] if s['id'] == (mode.get('command_skill') or route['primary_skill']))
    core = next(p['skills'] for p in data['profiles'] if p['id'] == 'finish-work-core')
    identity = f"{entry['pack']}:{entry['id']}"
    return {'skill': entry['id'], 'pack': entry['pack'], 'invocation': entry['invocation'],
            'in_core_profile': entry['id'] in core, 'availability': dict(entry['availability']),
            'command': {'codex': '$' + identity, 'claude': '/' + identity}}


def action_guidance(data: dict[str, Any], route: dict[str, Any], mode: dict[str, Any], client: str) -> str:
    """Describe the selected action, never infer installation or authorization."""
    entry = next(s for s in data['skills'] if s['id'] == (mode.get('command_skill') or route['primary_skill']))
    core = next(p['skills'] for p in data['profiles'] if p['id'] == 'finish-work-core')
    profile = 'Included in finish-work-core.' if entry['id'] in core else 'Outside finish-work-core; verify this additional source separately.'
    identity = f"{entry['pack']}:{entry['id']}"
    package = f"Action skill: {identity}. Package for this client: {entry['availability'][client]}. Invocation policy: {entry['invocation']}. {profile}"
    if client in ('codex', 'claude'):
        path = 'Native command when installed; verify the selected entry and successful loading. If missing, use ordinary task wording and report that no skill loaded.'
    else:
        path = 'Ordinary request: this prompt can request the stated work without invoking the action skill. Packaging does not establish upload, loading, or permission.'
    return f"{package} {path} Client support is recorded by date in docs/client-candidate-v0.19.0.md; check it before relying on a client. Sending the request authorizes only its stated scope."


def build_data(revision: str, root: Path = ROOT, verify_source: bool = True) -> dict[str, Any]:
    registry = json.loads((root / REGISTRY).read_text())
    catalog = json.loads((root / 'catalog/skills.json').read_text())['skills']
    errors = canonical_deltas.check(root) + migration_errors(root) + registry_errors(registry, {r['skill'] for r in catalog})
    if errors:
        raise ValueError('\n'.join(errors))
    if re.fullmatch('[0-9a-f]{40}', revision) is None:
        raise ValueError('discovery source must be a full commit')
    inputs = input_hashes(root)
    if verify_source:
        git(root, 'merge-base', '--is-ancestor', revision, 'HEAD')
        for path, digest in inputs.items():
            if sha(git(root, 'show', revision + ':' + path)) != digest:
                raise ValueError(f'discovery input drift from pinned source: {path}')
    migration = json.loads((root / MIGRATION).read_text())
    aliases = {r['new_id']: r['old_id'] for r in migration['entries']}
    skills = []
    for row in catalog:
        name = row['skill']
        meta = read_skill_metadata(root / 'skills' / name)
        interface = (root / 'skills' / name / 'agents/openai.yaml').read_text()
        match = re.search(r'^  display_name: "(.+)"$', interface, re.M)
        available = {c: 'packaged' for c in ('codex', 'claude', 'chatgpt', 'claude-web')}
        if meta['invocation'] == 'explicit':
            available['claude-web'] = 'archive prepared; upload held pending invocation control'
            available['chatgpt'] = 'archive prepared; receiving-surface control unverified'
        available['antigravity'] = 'excluded: explicit-only control unverified' if meta['invocation'] == 'explicit' else 'packaged'
        skills.append(dict(id=name, label=match[1] if match else name, pack=meta['plugin'],
                           description=meta['description'], invocation=meta['invocation'], risk_class=meta['risk_class'],
                           historical_names=[aliases[name]] if name in aliases else [], availability=available,
                           client_evidence='see_evidence_reference', evidence_reference='docs/client-candidate-v0.19.0.md'))
    data = dict(**registry, source_revision=revision, input_files=inputs, skills=skills,
                migration=migration, profiles=json.loads((root / 'catalog/profiles.json').read_text())['profiles'])
    for route in data['routes']:
        route['search_skills'] = route_skill_ids(route)
        for mode in route['modes']:
            mode['action_guidance'] = {client: action_guidance(data, route, mode, client) for client in data['clients']}
            mode['ordinary_prompts'] = {client: ordinary_prompt(prompt, client) for client, prompt in mode['prompts'].items()}
            mode['action'] = action_facts(data, route, mode)
            mode['request_parts'] = {
                style: {client: request_parts(text, data['standard_limits']) for client, text in texts.items()}
                for style, texts in (('native', mode['prompts']), ('ordinary', mode['ordinary_prompts']))}
    return data


def markdown(data: dict[str, Any], bundled: bool = False) -> str:
    lines = ['# Find your next workflow', '', 'Generated from one shared workflow registry for catalog version 0.19.0.', '',
             'Start with **Finish existing work**, then **Find out what remains - no edits** if you need to recover the state. Provide the repository and unfinished task or PR. The assistant discovers the branch and any saved plan. Repair and publication are separate choices.', '',
             'Selection is not execution. Check the installed version and entry first. If missing, use ordinary task wording and report that no skill loaded.', '',
             'Codex: select the matching installed entry; duplicate names require source checks. Claude Code: one leading command is portable across interfaces. Antigravity: ordinary requests preserve all explicit-only exclusions.', '',
             'Web accounts require their own uploaded source and loading checks; local installation does not establish web availability.', '',
             'A stack is optional. Add its guidance only after repository discovery. Packs distribute skills; finish-work-core is the focused nine-skill selection.', '']
    lines += ['## Contents', ''] + ['- [' + r['label'] + '](#' + re.sub(r'[^a-z0-9 -]', '', r['label'].lower()).replace(' ', '-') + ')' for r in data['routes']] + ['- [Catalog and historical names](#catalog-and-historical-names)', '']
    for route in data['routes']:
        lines += ['## ' + route['label'], '', f"Start here: `{route['primary_skill']}`. {route['why']}", '',
                  'Provide: ' + ', '.join(route['required_inputs']) + '.', '',
                  'Steps: ' + ' -> '.join(route['steps']) + '.', '',
                  'Synthetic result: ' + route['output_example'], '']
        if route['optional_skills']:
            lines += ['Optional specialists: ' + ', '.join(route['optional_skills']) + '.', '']
        for mode in route['modes']:
            lines += ['### ' + mode['label'], '', 'Finish line: ' + mode['scope'], '']
            if mode.get('command_skill'):
                entry = next(s for s in data['skills'] if s['id'] == mode['command_skill'])
                lines += [f"Native entry when installed: Codex `${entry['pack']}:{entry['id']}`; Claude Code `/{entry['pack']}:{entry['id']}`. Invocation: {entry['invocation']}. Antigravity and web prompts use ordinary requests; no excluded entry is implied.", '']
            for client, label in data['clients'].items():
                if bundled and client != 'antigravity':
                    continue
                lines += [f"{label}: {data['client_notes'][client]}", '', mode['action_guidance'][client], '',
                          'Ordinary request; no skill loading is implied. To invoke a verified installed entry, select it before sending this request.', '',
                          '```text', mode['ordinary_prompts'][client], '```', '']
    lines += ['## Catalog and historical names', '', '| Skill | Former name | Invocation |', '| --- | --- | --- |']
    for skill in data['skills']:
        lines += [f"| {skill['label']} (`{skill['id']}`) | {', '.join(skill['historical_names']) or 'New'} | {skill['invocation']} |"]
    lines += ['', 'Package availability, invocation policy, and observed behavior are separate. Client support is recorded by date in docs/client-candidate-v0.19.0.md. Historical names are lookup terms, never extra installed copies.', '']
    if not bundled:
        lines += ['Source revision: `' + data['source_revision'] + '`. File hashes: `catalog.json` alongside this guide.', '']
    return '\n'.join(lines)


def reader_guide(data: dict[str, Any]) -> str:
    lines = ['# Complete skill catalog', '', 'Generated from canonical metadata. Start with [the task chooser](start.md).', '',
             f"This catalog contains {len(data['skills'])} portable agent skills. Packs are distribution units, not recommended activation sets.", '']
    for pack in sorted({s['pack'] for s in data['skills']}):
        lines += ['## ' + pack, '']
        for s in (s for s in data['skills'] if s['pack'] == pack):
            lines += ['### ' + s['label'], '', f"[`{s['id']}`](../skills/{s['id']}/SKILL.md)", '', s['description'], '',
                      'Invocation: ' + s['invocation'] + '. Risk class: ' + s['risk_class'] + '.', '',
                      'Historical name: ' + (', '.join(s['historical_names']) or 'new in 0.19') + '.', '']
    return '\n'.join(lines)


def offline_html(data: dict[str, Any], root: Path = ROOT) -> str:
    e = html.escape
    cards = []
    for r in data['routes']:
        modes = ''.join('<details data-action-scope="' + e(m['id']) + '"' + (' open' if r['id'] == data['default_route'] and m['id'] == 'assess' else '') + '><summary>' + e(m['label']) + '</summary><p>' + e(m['scope']) + '</p>' +
                        ''.join('<h4>' + e(data['clients'][c]) + '</h4><p>' + e(m['action_guidance'][c]) + '</p><p>Ordinary request; no skill loading is implied.</p><pre tabindex="0">' + e(m['ordinary_prompts'][c]) + '</pre>' +
                                ('<details><summary>Use a verified installed entry</summary><pre tabindex="0">' + e(p) + '</pre></details>' if p != m['ordinary_prompts'][c] else '')
                                for c, p in m['prompts'].items()) + '</details>' for m in r['modes'])
        cards.append('<article id="' + e(r['id']) + '"><h2>' + e(r['label']) + '</h2><p>' + e(r['why']) + '</p><p>Start here: ' + e(r['primary_skill']) + '</p><p>Provide: ' + e(', '.join(r['required_inputs'])) + '</p><p>Synthetic output: ' + e(r['output_example']) + '</p>' + modes + '</article>')
    nav = ''.join('<a href="#' + e(r['id']) + '">' + e(r['label']) + '</a> ' for r in data['routes'][:7])
    catalog = ''.join('<li><strong>' + e(s['label']) + '</strong>: ' + e(s['id']) + ' (formerly ' + e(', '.join(s['historical_names']) or 'new') + '). ' + e(s['description']) + ' Invocation: ' + e(s['invocation']) + '.</li>' for s in data['skills'])
    payload = json.dumps(data, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    script = (root / 'scripts/discovery-search.js').read_text() + '\n' + (root / 'scripts/discovery-ui.js').read_text()
    style_block = (
        ':root{color-scheme:light dark;'
        '--bg-light:#faf8f3;--bg-dark:#111917;--bg:var(--bg-light);'
        '--surface-light:#ffffff;--surface-dark:#192421;--surface:var(--surface-light);'
        '--subtle-light:#eef2ee;--subtle-dark:#21302c;--subtle:var(--subtle-light);'
        '--text-light:#172c27;--text-dark:#ecf2ef;--text:var(--text-light);'
        '--muted-light:#3f544d;--muted-dark:#a8bcb4;--muted:var(--muted-light);'
        '--accent-light:#125d48;--accent-dark:#5ed4b0;--accent:var(--accent-light);'
        '--accent-hover-light:#0d4737;--accent-hover-dark:#7be0c1;--accent-hover:var(--accent-hover-light);'
        '--accent-soft-light:#e3f0ea;--accent-soft-dark:#1f3a32;--accent-soft:var(--accent-soft-light);'
        '--accent-text-light:#faf8f3;--accent-text-dark:#0b1c17;--accent-text:var(--accent-text-light);'
        '--border-light:#6b7f75;--border-dark:#6e8c81;--border:var(--border-light);'
        '--divider-light:#c5d3cc;--divider-dark:#2d4039;--divider:var(--divider-light);'
        '--focus-light:#0f5c45;--focus-dark:#7be0c1;--focus:var(--focus-light);'
        '--err-bg-light:#8c2323;--err-bg-dark:#f28b82;--err-bg:var(--err-bg-light);'
        '--err-text-light:#ffffff;--err-text-dark:#290909;--err-text:var(--err-text-light)}'
        '@media (prefers-color-scheme:dark){:root{'
        '--bg:var(--bg-dark);--surface:var(--surface-dark);--subtle:var(--subtle-dark);'
        '--text:var(--text-dark);--muted:var(--muted-dark);--accent:var(--accent-dark);'
        '--accent-hover:var(--accent-hover-dark);--accent-soft:var(--accent-soft-dark);'
        '--accent-text:var(--accent-text-dark);--border:var(--border-dark);'
        '--divider:var(--divider-dark);--focus:var(--focus-dark);'
        '--err-bg:var(--err-bg-dark);--err-text:var(--err-text-dark)}}'
        '@supports (color:light-dark(white,black)){:root{'
        '--bg:light-dark(var(--bg-light),var(--bg-dark));'
        '--surface:light-dark(var(--surface-light),var(--surface-dark));'
        '--subtle:light-dark(var(--subtle-light),var(--subtle-dark));'
        '--text:light-dark(var(--text-light),var(--text-dark));'
        '--muted:light-dark(var(--muted-light),var(--muted-dark));'
        '--accent:light-dark(var(--accent-light),var(--accent-dark));'
        '--accent-hover:light-dark(var(--accent-hover-light),var(--accent-hover-dark));'
        '--accent-soft:light-dark(var(--accent-soft-light),var(--accent-soft-dark));'
        '--accent-text:light-dark(var(--accent-text-light),var(--accent-text-dark));'
        '--border:light-dark(var(--border-light),var(--border-dark));'
        '--divider:light-dark(var(--divider-light),var(--divider-dark));'
        '--focus:light-dark(var(--focus-light),var(--focus-dark));'
        '--err-bg:light-dark(var(--err-bg-light),var(--err-bg-dark));'
        '--err-text:light-dark(var(--err-text-light),var(--err-text-dark))}}'
        'body{font:1.05rem/1.65 system-ui,-apple-system,sans-serif;margin:auto;padding:clamp(1rem,3vw,2.25rem);max-width:68rem;color:var(--text);background:var(--bg);accent-color:#125d48;accent-color:var(--accent)}'
        'a{color:var(--accent);text-underline-offset:.18em}'
        'nav{display:flex;gap:.55rem;flex-wrap:wrap;margin:1.1rem 0 1.5rem}'
        'nav a{display:inline-flex;align-items:center;min-height:2.5rem;padding:.35rem .85rem;border:1px solid var(--divider);border-radius:999px;background:var(--surface);text-decoration:none;font-weight:500;font-size:.95rem;transition:background-color .15s,border-color .15s}'
        'nav a:hover{background:var(--accent-soft);border-color:var(--accent)}'
        'article{background:var(--surface);border:1px solid var(--divider);border-radius:.75rem;padding:1.25rem 1.35rem;margin-top:1.25rem}'
        'article h2,article h3{margin-top:0}'
        'details{border:1px solid var(--divider);border-radius:.55rem;padding:.75rem 1rem;margin-top:.85rem;background:var(--bg)}'
        'summary{font-weight:600;cursor:pointer;list-style-position:outside}'
        'pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:var(--subtle);color:var(--text);border:1px solid var(--divider);padding:1rem;border-radius:.45rem;margin:.85rem 0}'
        '.controls{display:flex;flex-wrap:wrap;gap:.85rem 1.25rem;align-items:start;margin:1.25rem 0;padding:1rem 1.1rem;background:var(--surface);border:1px solid var(--divider);border-radius:.75rem}'
        '.field{display:flex;flex-direction:column;gap:.35rem;flex:1 1 11rem;min-width:0}'
        '.search-field{flex:2 1 18rem}.field label{font-weight:600;font-size:.95rem}'
        '.field-hint{font-size:.88rem;color:var(--muted)}'
        'kbd{font:600 .85em/1 ui-monospace,SFMono-Regular,Menlo,monospace;padding:.12rem .4rem;border:1px solid var(--border);border-radius:.3rem;background:var(--subtle);color:var(--text)}'
        '.invocation-help{color:var(--muted);margin:.6rem 0 1rem}'
        '.results-bar{display:flex;flex-wrap:wrap;gap:.75rem 1rem;align-items:center;justify-content:space-between;margin:1rem 0}'
        '.results-summary{margin:0;color:var(--muted);font-weight:500}'
        'input,select,button{font:inherit;font-size:max(1rem,1em);max-width:100%;min-height:3rem;padding:.55rem .9rem;box-sizing:border-box;border:1px solid var(--border);border-radius:.5rem;background:var(--surface);color:var(--text);margin:0;transition:background-color .15s,border-color .15s,color .15s}'
        '.field input,.field select{width:100%}'
        'button{background:var(--accent);color:var(--accent-text);border-color:var(--accent);font-weight:600;cursor:pointer}'
        'button:hover{background:var(--accent-hover);border-color:var(--accent-hover)}'
        '.clear-search{min-height:2.5rem;padding:.35rem .85rem;background:var(--surface);color:var(--text);border-color:var(--border);font-weight:500;font-size:.95rem}'
        '.clear-search:hover{background:var(--accent-soft);border-color:var(--accent)}'
        '.copy-button[data-copied]{background:var(--accent-hover);border-color:var(--accent-hover)}'
        '.copy-button[data-failed]{background:var(--err-bg);border-color:var(--err-bg);color:var(--err-text)}'
        '.empty-state{background:var(--surface);border:1px dashed var(--border);border-radius:.75rem;padding:1.25rem 1.35rem;margin:1rem 0}'
        '.empty-state h3{margin-top:0}'
        '.recovery-actions{display:flex;flex-wrap:wrap;gap:.65rem;margin:1rem 0 0}'
        '.recovery-actions button{background:var(--surface);color:var(--text);border-color:var(--border);font-weight:500;text-align:left}'
        '.recovery-actions button:hover{background:var(--accent-soft);border-color:var(--accent)}'
        '.recovery-actions .chip-clear{background:var(--subtle);font-weight:600}'
        '.live-status{margin:.75rem 0;padding:.55rem .85rem;border-left:4px solid var(--accent);background:var(--accent-soft);color:var(--text);border-radius:0 .4rem .4rem 0;font-weight:500}'
        '.live-status:empty{margin:0;padding:0;border:0;background:transparent}'
        ':focus-visible{outline:3px solid var(--focus);outline-offset:3px}'
        'h1,h2,h3{line-height:1.25}li{margin:.65rem 0}[hidden]{display:none}'
        '@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important}}'
        '@media (forced-colors:active){article,details,pre,.controls,.empty-state,kbd,nav a,.recovery-actions button,.clear-search,.copy-button{border:1px solid CanvasText}:focus-visible{outline:3px solid Highlight}}'
    )
    document: str = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>Find your next workflow - Measured Skills</title><style>' + style_block + '</style><main><h1>Finish the next piece of work</h1><p>Measured Skills 0.19.0. Nothing executes when you choose a route. No login, network calls, saved search text or installation.</p><p>Available source: ' + e(data['available_version']) + '. Installed names may differ; verify source and loading before using a command.</p><nav aria-label="Tasks">' + nav + '</nav><section id="interactive" hidden></section><section aria-label="Finish-work sequence"><h2>A small, complete repair</h2><p>Recover -> Plan -> Repair -> Check -> Review -> Verify. Findings return to Repair; blocked work stays visible.</p></section><section aria-label="Evidence ladder"><h2>What each result tells you</h2><ol><li>Source inspection: what the code says.</li><li>Local checks: what ran in this checkout.</li><li>Client behavior: what this installed client actually loaded and did.</li><li>Remote CI: what the host checked at its recorded revision.</li><li>Deployed behavior: what was observed in the receiving environment.</li></ol><p>No rung automatically establishes the next.</p></section><section id="static-guide">' + ''.join(cards) + '</section><details id="catalog"><summary>Browse all ' + str(len(data['skills'])) + ' skills</summary><ul>' + catalog + '</ul></details><p>Source revision: ' + e(data['source_revision']) + '. Client support is recorded by date in docs/client-candidate-v0.19.0.md.</p></main><script type="application/json" id="catalog-data">' + payload + '</script><script>' + script + '</script></html>\n'
    return document


def generated_files(data: dict[str, Any], root: Path = ROOT) -> dict[str, bytes]:
    files = {'dist/discovery/search.js': (root / 'scripts/discovery-search.js').read_bytes(), EXPORT: encoded(data), 'dist/discovery/guide.md': markdown(data).encode(),
             'dist/discovery/index.html': offline_html(data, root).encode(), GENERATED_INDEX: markdown(data, bundled=True).encode(),
             'docs/skill-catalog-reader-guide.md': reader_guide(data).encode()}
    files['dist/discovery/hashes.json'] = encoded({p: sha(v) for p, v in files.items()})
    return files


def check(root: Path = ROOT) -> list[str]:
    try:
        previous = json.loads((root / EXPORT).read_text())
        data = build_data(previous['source_revision'], root)
        return [f'discovery output drift: {p}' for p, value in generated_files(data, root).items()
                if not (root / p).is_file() or (root / p).read_bytes() != value]
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [f'discovery: {error}']


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-revision')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        errors = check()
        print('\n'.join(errors) if errors else 'Discovery exports match their committed sources.')
        return int(bool(errors))
    if not args.source_revision:
        parser.error('--source-revision is required for generation')
    data = build_data(args.source_revision)
    for path, payload in generated_files(data).items():
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    print('Discovery exports generated; nothing installed or published.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
