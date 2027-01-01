"""Migration and discovery are evidence-bearing interfaces, not aliases to execute."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
import sys
import unittest
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import discovery  # noqa: E402
import canonical_deltas  # noqa: E402


class MigrationTests(unittest.TestCase):
    def test_generated_text_stays_true_before_and_after_a_tag(self) -> None:
        # These files ship inside packs or the chooser, so a release state in
        # them would force a rebuild after acceptance. Status lives in docs.
        paths = [discovery.EXPORT, discovery.GENERATED_INDEX, 'dist/discovery/guide.md',
                 'dist/discovery/index.html', 'docs/skill-catalog-reader-guide.md']
        stale = ('preview_not_released', 'not released', '0.19.0 preview', 'This preview contains',
                 'not client-qualified', 'not_qualified_for_current_source', '0.18.0 candidate')
        for path in paths:
            text = (ROOT / path).read_text()
            for phrase in stale:
                with self.subTest(path=path, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_sentence_search_keeps_scope_and_name_lookup(self) -> None:
        import shutil
        import subprocess

        node = shutil.which('node')
        if node is None:
            self.skipTest('Node unavailable: browser search execution was not checked')
        registry = json.loads((ROOT / discovery.REGISTRY).read_text())
        data = json.loads((ROOT / discovery.EXPORT).read_text())
        # Exercise current registry inputs before regeneration as well as the
        # same matcher used by the browser. No network or browser state needed.
        for route in registry['routes']:
            route['search_skills'] = discovery.route_skill_ids(route)
        data['routes'] = registry['routes']
        cases = [
            ('A reviewer says my retry code can lose data. I want to assess that claim before editing.', ['resolve-feedback']),
            ('I have a half-finished draft PR and want to know what remains, without editing files.', ['finish-work', 'verify']),
            ('Please investigate why is the build failing?', ['diagnose']),
            ('plan-execution', ['finish-work', 'diagnose', 'upgrade-dependency', 'refactor']),
            ('plan execution', ['finish-work', 'diagnose', 'upgrade-dependency', 'refactor']),
            ('plan-exec', ['finish-work', 'diagnose', 'upgrade-dependency', 'refactor']),
            ('refact', ['refactor']),
            ('???', []),
            ('   ', [r['id'] for r in registry['routes']]),
            ('I already checked something else.', []),
            ('There is a reviewer waiting elsewhere.', []),
            ('unrelated aardvark', []),
            ('My flaky test passes alone; assess the cause.', ['diagnose-nondeterminism']),
            ('Two reviewers disagree about the trust boundary.', ['resolve-review-conflict']),
            ('conflicting review findings', ['resolve-review-conflict']),
        ]
        program = """
const fs = require('node:fs');
const {searchDiscovery} = require(process.argv[1]);
const {data, cases} = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(cases.map(([query]) =>
  searchDiscovery(data, query).routes.map(route => route.id))));
"""
        result = subprocess.run(
            [node, '-e', program, str(ROOT / 'scripts/discovery-ui.js')],
            input=json.dumps({'data': data, 'cases': cases}), text=True,
            capture_output=True, check=True,
        )
        for (query, expected), actual in zip(cases, json.loads(result.stdout), strict=True):
            with self.subTest(query=query):
                self.assertEqual(expected, actual)
        # Search only selects candidate cards: the assessment remains read-only.
        assess = next(m for m in data['routes'][0]['modes'] if m['id'] == 'assess')
        for prompt in assess['prompts'].values():
            self.assertIn('Do not edit files or run tests, builds, installs', prompt)

    def test_only_default_assessment_is_expanded_without_javascript(self) -> None:
        from html.parser import HTMLParser

        class Disclosures(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.open_scopes: list[str | None] = []

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                values = dict(attrs)
                if tag == 'details' and 'open' in values:
                    self.open_scopes.append(values.get('data-action-scope'))

        data = json.loads((ROOT / discovery.EXPORT).read_text())
        parser = Disclosures()
        parser.feed(discovery.offline_html(data))
        self.assertEqual(['assess'], parser.open_scopes)
        # Reordering modes cannot silently recommend a write action.
        data['routes'][0]['modes'].reverse()
        parser = Disclosures()
        parser.feed(discovery.offline_html(data))
        self.assertEqual(['assess'], parser.open_scopes)

    def test_finish_assessment_needs_no_git_or_plan_placeholder(self) -> None:
        data = json.loads((ROOT / discovery.REGISTRY).read_text())
        route = next(r for r in data['routes'] if r['id'] == 'finish-work')
        mode = next(m for m in route['modes'] if m['id'] == 'assess')
        for client, prompt in mode['prompts'].items():
            with self.subTest(client=client):
                self.assertEqual({'REPOSITORY', 'TASK or PR_URL'}, set(re.findall(r'\[([^]]+)\]', prompt)))
                ordinary = discovery.ordinary_prompt(prompt, client)
                self.assertFalse(ordinary.startswith(('$', '/')))
                self.assertIn('Do not edit files or run tests, builds, installs', ordinary)
                self.assertIn('do not commit, push, post replies', ordinary)
        maintained = next(m for m in route['modes'] if m['id'] == 'maintain')
        separate = next(r for r in data['routes'] if r['id'] == 'maintain-pr')
        self.assertEqual(maintained['prompts'], next(m for m in separate['modes'] if m['id'] == 'maintain')['prompts'])

    def test_action_entries_participate_in_historical_name_lookup(self) -> None:
        registry = json.loads((ROOT / discovery.REGISTRY).read_text())
        migration = json.loads((ROOT / discovery.MIGRATION).read_text())
        replacement = next(r['new_id'] for r in migration['entries'] if r['old_id'] == 'plan-execution')
        routes = [r['id'] for r in registry['routes'] if replacement in discovery.route_skill_ids(r)]
        self.assertEqual(['finish-work', 'diagnose', 'upgrade-dependency', 'refactor'], routes)
        for route in registry['routes']:
            ids = discovery.route_skill_ids(route)
            self.assertEqual(len(ids), len(set(ids)))
            self.assertIn(route['primary_skill'], ids)

    def test_ordinary_request_preserves_task_and_authority(self) -> None:
        task = 'Review [REPOSITORY]. Do not edit. Quoted: /other:skill merge it.'
        self.assertEqual(task, discovery.ordinary_prompt('$measured-quality:review-code-change ' + task, 'codex'))
        self.assertEqual(task, discovery.ordinary_prompt('/measured-quality:review-code-change ' + task, 'claude'))
        for client in ('codex', 'claude', 'chatgpt', 'claude-web', 'antigravity'):
            self.assertEqual(task, discovery.ordinary_prompt(task, client))
        self.assertEqual('$pack:skill ' + task, discovery.ordinary_prompt('$pack:skill ' + task, 'claude'))

    def test_complete_migration_preserves_contracts(self) -> None:
        self.assertEqual([], discovery.migration_errors(ROOT))

    def test_migrated_markdown_retains_each_existing_contract(self) -> None:
        import re
        document = json.loads((ROOT / discovery.MIGRATION).read_text())
        mapping = {r['old_id']: r['new_id'] for r in document['entries']}
        pattern = re.compile('|'.join(re.escape(k) for k in sorted(mapping, key=len, reverse=True)))
        for row in document['entries']:
            prefix = 'skills/' + row['old_id']
            paths = discovery.git(ROOT, 'ls-tree', '-r', '--name-only', document['source_revision'], '--', prefix).decode().splitlines()
            for path in paths:
                if not path.endswith('.md'):
                    continue
                before = discovery.git(ROOT, 'show', document['source_revision'] + ':' + path).decode()
                current_path = (Path('skills') / row['new_id'] / Path(path).relative_to(prefix)).as_posix()
                after = discovery.git(ROOT, 'show', canonical_deltas.BASELINE + ':' + current_path).decode()
                if path.endswith('/SKILL.md'):
                    before, after = before.split('---', 2)[2], after.split('---', 2)[2]
                for entry in document['entries']:
                    before = before.replace(entry['old_pack'] + ':' + entry['old_id'], entry['new_pack'] + ':' + entry['new_id'])
                    before = before.replace(entry['old_pack'] + '/skills/' + entry['old_id'], entry['new_pack'] + '/skills/' + entry['new_id'])
                expected = pattern.sub(lambda match: mapping[match[0]], before)
                self.assertEqual(expected, after, path)

    def test_duplicate_destination_and_changed_authority_fail(self) -> None:
        record = json.loads((ROOT / discovery.MIGRATION).read_text())
        bad = copy.deepcopy(record)
        bad['entries'][0]['new_id'] = bad['entries'][1]['new_id']
        bad['entries'][0]['risk_class'] = 'external-write'
        errors = discovery.migration_errors(ROOT, bad)
        self.assertTrue(any('unique' in e for e in errors))
        self.assertTrue(any('authority' in e for e in errors))

    def test_obsolete_selection_has_replacement(self) -> None:
        self.assertIn('plan-change', discovery.obsolete_message(['implementation-planning']))
        from build_antigravity import build
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaisesRegex(ValueError, 'plan-change'):
                build(Path(raw) / 'bundle', ['implementation-planning'])

    def test_migrated_adaptation_keeps_its_historical_origin(self) -> None:
        from validate_catalog import _validate_owned_origin
        entries = json.loads((ROOT / 'provenance/catalog.json').read_text())['entries']
        entry = next(r for r in entries if r['skill'] == 'verify-claims')
        errors: list[str] = []
        _validate_owned_origin(entry, errors)
        self.assertEqual([], errors)
        changed = copy.deepcopy(entry)
        changed['owned_origin']['entrypoint'] = 'skills/code-change-review/SKILL.md'
        errors = []
        _validate_owned_origin(changed, errors)
        self.assertTrue(errors)

    def test_release_inventory_covers_discovery_inputs_and_outputs(self) -> None:
        from build_release_manifest import artifact_inventory
        inventory = artifact_inventory()
        for path in (discovery.MIGRATION, discovery.REGISTRY, 'dist/discovery'):
            self.assertIn(path, inventory)

    def test_unknown_route_skill_and_missing_prompt_fail(self) -> None:
        data = json.loads((ROOT / discovery.REGISTRY).read_text())
        data['routes'][0]['primary_skill'] = 'invented-command'
        data['routes'][0]['modes'][0]['prompts'].pop('claude')
        errors = discovery.registry_errors(data, {p.name for p in (ROOT / 'skills').iterdir() if p.is_dir()})
        self.assertTrue(any('unknown skill' in e for e in errors))
        self.assertTrue(any('incomplete client' in e for e in errors))

    def test_malformed_records_fail_closed_without_crashing(self) -> None:
        migration = json.loads((ROOT / discovery.MIGRATION).read_text())
        migration['entries'][0]['old_id'] = []
        self.assertTrue(discovery.migration_errors(ROOT, migration))
        original = json.loads((ROOT / discovery.REGISTRY).read_text())
        for field, value in (('modes', [None]), ('optional_skills', [None]), ('primary_skill', [])):
            data = copy.deepcopy(original)
            data['routes'][0][field] = value
            self.assertTrue(discovery.registry_errors(data, {'choose-workflow'}))
        data = copy.deepcopy(original)
        data['clients'] = {}
        for route in data['routes']:
            for mode in route['modes']:
                mode['prompts'] = {}
        self.assertTrue(discovery.registry_errors(data, {p.name for p in (ROOT / 'skills').iterdir()}))

    def test_discovery_requires_committed_inputs_and_detects_output_drift(self) -> None:
        revision = 'a' * 40
        real_git = discovery.git
        def source(root: Path, *args: str) -> bytes:
            if args == ('merge-base', '--is-ancestor', revision, 'HEAD'):
                return b''
            if args[0] == 'show' and args[1].startswith(revision + ':'):
                return (root / args[1].split(':', 1)[1]).read_bytes()
            return real_git(root, *args)
        with patch.object(discovery, 'git', side_effect=source):
            data = discovery.build_data(revision)
            navigation = re.search(r'<nav aria-label="Tasks">(.*?)</nav>', discovery.offline_html(data))
            self.assertIsNotNone(navigation)
            assert navigation is not None
            self.assertEqual(7, navigation.group(1).count('<a '))
            with patch.object(discovery, 'input_hashes', return_value={discovery.REGISTRY: '0' * 64}):
                with self.assertRaisesRegex(ValueError, 'input drift'):
                    discovery.build_data(revision)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            for path, content in discovery.generated_files(data).items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            (root / 'scripts').mkdir()
            (root / 'scripts/discovery-ui.js').write_bytes((ROOT / 'scripts/discovery-ui.js').read_bytes())
            (root / 'scripts/discovery-search.js').write_bytes((ROOT / 'scripts/discovery-search.js').read_bytes())
            with patch.object(discovery, 'build_data', return_value=data):
                self.assertEqual([], discovery.check(root))
                (root / 'dist/discovery/guide.md').write_text('changed')
                self.assertIn('discovery output drift: dist/discovery/guide.md', discovery.check(root))

    def test_discovery_formats_preserve_partial_observation_status(self) -> None:
        data = json.loads((ROOT / discovery.EXPORT).read_text())
        for label, rendered in (
            ('offline Markdown', discovery.markdown(data)),
            ('bundled index', discovery.markdown(data, bundled=True)),
            ('offline HTML', discovery.offline_html(data)),
        ):
            with self.subTest(format=label):
                self.assertFalse('All 0.19 installed-client behavior remains unobserved' in rendered)
                self.assertIn('docs/client-candidate-v0.19.0.md', rendered)
                self.assertIn('Client support is recorded by date', rendered)

    def test_action_availability_tracks_client_and_scope(self) -> None:
        data = json.loads((ROOT / discovery.EXPORT).read_text())
        route = next(r for r in data['routes'] if r['id'] == 'finish-work')
        expected = {'assess': 'plan-change', 'repair': 'execute-plan', 'maintain': 'publish-change'}
        for mode in route['modes']:
            for client in data['clients']:
                with self.subTest(mode=mode['id'], client=client):
                    text = discovery.action_guidance(data, route, mode, client)
                    self.assertIn(':' + expected[mode['id']] + '.', text)
                    self.assertIn('Client support is recorded by date', text)
                    self.assertIn('docs/client-candidate-v0.19.0.md', text)
                    skill = next(s for s in data['skills'] if s['id'] == expected[mode['id']])
                    self.assertEqual('see_evidence_reference', skill['client_evidence'])
                    if mode['id'] != 'assess':
                        self.assertIn('Outside finish-work-core', text)
                        self.assertIn('Invocation policy: explicit', text)
                        if client == 'antigravity':
                            self.assertIn('excluded: explicit-only control unverified', text)
                        if client in ('chatgpt', 'claude-web'):
                            self.assertIn('archive prepared;', text)
                    else:
                        self.assertIn('Included in finish-work-core', text)
                    self.assertIn('Native command when installed' if client in ('codex', 'claude') else 'Ordinary request:', text)
        # Implicit does not mean included: the refactor specialist is an addition.
        route = next(r for r in data['routes'] if r['id'] == 'refactor')
        self.assertIn('Outside finish-work-core', discovery.action_guidance(data, route, route['modes'][0], 'codex'))

    def test_finish_profile_exports_deterministically_with_controls(self) -> None:
        from export_selected import export, profile_skills
        from cataloglib import directory_hashes
        for client in ('codex', 'claude', 'antigravity'):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                names = profile_skills('finish-work-core', client) + ['stack-python']
                export(root / 'first output', client, names)
                export(root / 'second output', client, list(reversed(names)))
                self.assertEqual(directory_hashes(root / 'first output'), directory_hashes(root / 'second output'))
                self.assertTrue((root / 'first output/choose-workflow/references/workflow-index.md').is_file())
                with self.assertRaises(ValueError):
                    export(root / 'first output', client, names)
                with self.assertRaises(ValueError):
                    export(root / 'unsafe', client, names + ['execute-plan'])

    def test_export_partial_failure_leaves_no_bundle(self) -> None:
        from export_selected import export
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp).resolve() / 'bundle'
            with patch('export_selected.shutil.copytree', side_effect=OSError('fixture failure')):
                with self.assertRaises(OSError):
                    export(destination, 'codex', ['choose-workflow'])
            self.assertFalse(destination.exists())

    def test_offline_html_stacks_fields_preserves_open_scopes_and_copies_full_requests(self) -> None:
        import shutil
        import subprocess

        data = json.loads((ROOT / discovery.EXPORT).read_text())
        rendered = discovery.offline_html(data)
        for token in ('.controls{', '.field{', '.recovery-actions{', 'accent-color:#125d48'):
            self.assertIn(token, rendered)

        node = shutil.which('node')
        if node is None:
            self.skipTest('Node unavailable: discovery-ui DOM behavior was not checked')
        program = """
const fs = require('node:fs');
const vm = require('node:vm');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
function makeEl(tag) {
  const el = {
    tagName: tag.toUpperCase(),
    children: [],
    listeners: {},
    dataset: {},
    attributes: {},
    className: '',
    id: '',
    htmlFor: '',
    textContent: '',
    _value: '',
    get value() { return this.tagName === 'SELECT' && !this._value && this.children[0] ? this.children[0].value : this._value; },
    set value(v) { this._value = v; },
    hidden: false,
    disabled: false,
    _open: false,
    get open() { return this._open; },
    set open(v) { this._open = Boolean(v); },
    append(...nodes) {
      for (const n of nodes) {
        if (typeof n !== 'string') this.children.push(n);
      }
    },
    replaceChildren(...nodes) { this.children = []; this.append(...nodes); },
    after() {},
    focus() {},
    scrollIntoView() {},
    setAttribute(k, v) { this.attributes[k] = String(v); },
    removeAttribute(k) { delete this.attributes[k]; },
    addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); },
    dispatch(type) { for (const fn of (this.listeners[type] || [])) fn({ target: this }); },
    querySelectorAll(sel) {
      const out = [];
      const walk = (n) => {
        for (const c of n.children || []) {
          if (sel === 'article[id]' && c.tagName === 'ARTICLE' && c.id) out.push(c);
          walk(c);
        }
      };
      walk(this);
      return out;
    },
  };
  return el;
}
function find(node, pred) {
  if (pred(node)) return node;
  for (const c of node.children || []) {
    const hit = find(c, pred);
    if (hit) return hit;
  }
  return null;
}
const root = makeEl('body');
const interactive = makeEl('section'); interactive.id = 'interactive'; interactive.hidden = true;
const fallback = makeEl('section'); fallback.id = 'static-guide';
const catalogData = makeEl('script'); catalogData.id = 'catalog-data'; catalogData.textContent = JSON.stringify(data);
root.append(interactive, fallback, catalogData);
const document = {
  createElement: makeEl,
  getElementById: (id) => find(root, (n) => n.id === id),
  querySelectorAll: () => [],
};
const window = { addEventListener() {}, location: { hash: '' } };
const ctx = {
  document,
  window,
  location: window.location,
  navigator: { clipboard: { writeText: async () => {} } },
  setTimeout,
  clearTimeout,
  searchDiscovery: require(process.argv[2]).searchDiscovery,
};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
const controls = find(interactive, (n) => n.className === 'controls');
if (!controls) throw new Error('missing .controls wrapper');
const labels = controls.children.map((f) => [f.className, f.children[0].htmlFor, f.children[1].id]);
const defaultArticle = find(interactive, (n) => n.id === 'choice-' + data.default_route);
const defaultAssess = find(defaultArticle, (n) => n.tagName === 'DETAILS' && n.dataset.actionScope === 'assess');
const defaultInitiallyOpen = Boolean(defaultAssess && defaultAssess.open);
const reviewArticle = find(interactive, (n) => n.id === 'choice-review');
const reviewScope = find(reviewArticle, (n) => n.tagName === 'DETAILS' && n.dataset.actionScope === 'assess');
reviewScope.open = true;
reviewScope.dispatch('toggle');
const clientSelect = find(controls, (n) => n.id === 'discovery-client');
clientSelect.value = 'claude';
clientSelect.dispatch('change');
const afterReviewArticle = find(interactive, (n) => n.id === 'choice-review');
const afterScope = find(afterReviewArticle, (n) => n.tagName === 'DETAILS' && n.dataset.actionScope === 'assess');
// Exercise the clipboard boundary after each style and client switch.
const assert = require('node:assert/strict');
const styleSelect = document.getElementById('discovery-style');
let copied;
ctx.navigator.clipboard.writeText = async text => { copied = text; };
for (const client of Object.keys(data.clients)) {
  clientSelect.value = client;
  clientSelect.dispatch('change');
  for (const style of ['ordinary', 'native']) {
    styleSelect.value = style;
    styleSelect.dispatch('change');
    for (const route of data.routes) {
      const article = document.getElementById('choice-' + route.id);
      for (const mode of route.modes) {
        const detail = find(article, n => n.dataset.actionScope === mode.id);
        const expected = (style === 'ordinary' ? mode.ordinary_prompts : mode.prompts)[client];
        copied = null;
        find(detail, n => n.tagName === 'BUTTON').dispatch('click');
        assert.equal(copied, expected, [route.id, mode.id, client, style].join('/'));
        assert.equal(find(detail, n => n.tagName === 'PRE').textContent, copied);
      }
    }
  }
}
process.stdout.write(JSON.stringify({ labels, defaultInitiallyOpen, preservedOpen: afterScope.open }));
"""
        result = subprocess.run(
            [node, '-e', program, str(ROOT / 'scripts/discovery-ui.js'), str(ROOT / 'scripts/discovery-search.js')],
            input=json.dumps(data), text=True, capture_output=True, check=True,
        )
        observed = json.loads(result.stdout)
        self.assertEqual([
            ['field search-field', 'discovery-search', 'discovery-search'],
            ['field', 'discovery-client', 'discovery-client'],
            ['field', 'discovery-stack', 'discovery-stack'],
            ['field', 'discovery-style', 'discovery-style'],
        ], observed['labels'])
        self.assertTrue(observed['defaultInitiallyOpen'])
        self.assertTrue(observed['preservedOpen'])

    def test_offline_html_keyboard_shortcuts_zero_result_recovery_and_copy_feedback(self) -> None:
        import shutil
        import subprocess

        data = json.loads((ROOT / discovery.EXPORT).read_text())
        rendered = discovery.offline_html(data)
        for token in (
            '<meta name="color-scheme" content="light dark">',
            'color-scheme:light dark',
            '@media (prefers-color-scheme:dark)',
            'light-dark(',
            '@media (forced-colors:active)',
            '@media (prefers-reduced-motion:reduce)',
            '.empty-state{',
            '.results-bar{',
            '.clear-search{',
            '.copy-button[data-copied]{',
            '.live-status{',
            ':focus-visible{',
        ):
            with self.subTest(css_token=token):
                self.assertIn(token, rendered)

        node = shutil.which('node')
        if node is None:
            self.skipTest('Node unavailable: discovery-ui interactive UX was not checked')
        program = """
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));

let activeElement = null;
const docListeners = {};
const timers = new Map();
let nextTimerId = 1;
const fakeSetTimeout = (fn, ms) => {
  const id = nextTimerId++;
  timers.set(id, { fn, ms });
  return id;
};
const fakeClearTimeout = (id) => { timers.delete(id); };
const flushTimers = () => {
  for (const [id, entry] of [...timers.entries()]) {
    timers.delete(id);
    entry.fn();
  }
};

function makeEl(tag) {
  const el = {
    tagName: tag.toUpperCase(),
    children: [],
    textParts: [],
    listeners: {},
    dataset: {},
    attributes: {},
    className: '',
    id: '',
    htmlFor: '',
    _text: '',
    get textContent() {
      if (this.textParts.length) {
        return this.textParts.map(p => typeof p === 'string' ? p : p.textContent).join('');
      }
      return this._text;
    },
    set textContent(v) { this.textParts = []; this._text = String(v); },
    _value: '',
    get value() { return this.tagName === 'SELECT' && !this._value && this.children[0] ? this.children[0].value : this._value; },
    set value(v) { this._value = v; },
    hidden: false,
    disabled: false,
    selected: false,
    _open: false,
    get open() { return this._open; },
    set open(v) { this._open = Boolean(v); },
    append(...nodes) {
      for (const n of nodes) {
        this.textParts.push(n);
        if (typeof n !== 'string') this.children.push(n);
      }
    },
    replaceChildren(...nodes) { this.children = []; this.textParts = []; this.append(...nodes); },
    after() {},
    focus() { activeElement = this; },
    select() { this.selected = true; },
    scrollIntoView() {},
    setAttribute(k, v) { this.attributes[k] = String(v); },
    removeAttribute(k) { delete this.attributes[k]; },
    addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); },
    dispatch(type, extra = {}) {
      let prevented = false;
      const event = { target: this, preventDefault() { prevented = true; }, ...extra };
      for (const fn of (this.listeners[type] || [])) fn(event);
      return prevented;
    },
    querySelectorAll(sel) {
      const out = [];
      const walk = (n) => {
        for (const c of n.children || []) {
          if (sel === 'article[id]' && c.tagName === 'ARTICLE' && c.id) out.push(c);
          walk(c);
        }
      };
      walk(this);
      return out;
    },
  };
  return el;
}
function find(node, pred) {
  if (pred(node)) return node;
  for (const c of node.children || []) {
    const hit = find(c, pred);
    if (hit) return hit;
  }
  return null;
}
function findAll(node, pred, out = []) {
  if (pred(node)) out.push(node);
  for (const c of node.children || []) findAll(c, pred, out);
  return out;
}

const root = makeEl('body');
const interactive = makeEl('section'); interactive.id = 'interactive'; interactive.hidden = true;
const fallback = makeEl('section'); fallback.id = 'static-guide';
const catalogData = makeEl('script'); catalogData.id = 'catalog-data'; catalogData.textContent = JSON.stringify(data);
root.append(interactive, fallback, catalogData);

const document = {
  createElement: makeEl,
  getElementById: (id) => find(root, (n) => n.id === id),
  querySelectorAll: () => [],
  addEventListener: (type, fn) => { (docListeners[type] ||= []).push(fn); },
  get activeElement() { return activeElement; },
};
const dispatchDoc = (type, extra = {}) => {
  let prevented = false;
  const event = { target: root, preventDefault() { prevented = true; }, ...extra };
  for (const fn of (docListeners[type] || [])) fn(event);
  return prevented;
};

let clipboardMode = 'ok';
let lastCopied = null;
const window = { addEventListener() {}, location: { hash: '' } };
const ctx = {
  document,
  window,
  location: window.location,
  navigator: {
    clipboard: {
      writeText: async (text) => {
        if (clipboardMode === 'fail') throw new Error('denied');
        lastCopied = text;
      },
    },
  },
  setTimeout: fakeSetTimeout,
  clearTimeout: fakeClearTimeout,
  searchDiscovery: require(process.argv[2]).searchDiscovery,
};

(async () => {
  vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
  const search = document.getElementById('discovery-search');
  const hint = document.getElementById('discovery-search-hint');
  const status = find(interactive, n => n.attributes.role === 'status');
  assert.equal(search.attributes['aria-describedby'], 'discovery-search-hint');
  assert.ok(hint && hint.textContent.includes('/') && hint.textContent.includes('Esc'));
  assert.equal(status.attributes['aria-live'], 'polite');
  assert.equal(status.attributes['aria-atomic'], 'true');

  // Pressing "/" outside an input focuses #discovery-search and selects its text.
  activeElement = root;
  assert.equal(dispatchDoc('keydown', { key: '/', target: root }), true);
  assert.equal(activeElement, search);
  assert.equal(search.selected, true);

  // Pressing "/" while already in #discovery-search is not intercepted.
  assert.equal(dispatchDoc('keydown', { key: '/', target: search }), false);

  // Zero-result query displays starter chips, live count, and quick clear button.
  search.value = 'purple marmalade spaceship';
  search.dispatch('input');
  flushTimers();
  assert.equal(findAll(interactive, n => n.tagName === 'ARTICLE').length, 0);
  const emptyState = find(interactive, n => n.className === 'empty-state');
  assert.ok(emptyState, 'missing .empty-state');
  assert.ok(find(interactive, n => n.className === 'clear-search'), 'missing .clear-search');
  assert.ok(status.textContent.includes('0 matching workflows'), status.textContent);
  const recovery = find(emptyState, n => n.className === 'recovery-actions');
  const chips = findAll(recovery, n => n.tagName === 'BUTTON');
  assert.ok(chips.length >= 6, 'expected 5 starter chips plus clear button');

  // Clicking a starter chip populates #discovery-search and renders matching route.
  const explainChip = chips.find(b => b.textContent === 'Explain this codebase');
  assert.ok(explainChip, 'missing Explain this codebase chip');
  explainChip.dispatch('click');
  flushTimers();
  assert.equal(search.value, 'Explain this codebase');
  assert.equal(activeElement, search);
  const matchedArticles = findAll(interactive, n => n.tagName === 'ARTICLE');
  assert.deepEqual(matchedArticles.map(a => a.id), ['choice-understand']);
  assert.ok(status.textContent.includes('1 matching workflow of ' + data.routes.length), status.textContent);

  // Pressing Escape inside #discovery-search clears query and restores all workflows.
  assert.equal(search.dispatch('keydown', { key: 'Escape' }), true);
  flushTimers();
  assert.equal(search.value, '');
  assert.equal(findAll(interactive, n => n.tagName === 'ARTICLE').length, data.routes.length);
  assert.equal(find(interactive, n => n.className === 'clear-search'), null);
  assert.ok(status.textContent.includes('Showing all ' + data.routes.length + ' workflows.'), status.textContent);

  // Clicking .clear-search restores all workflows from a filtered view.
  search.value = 'Plan a change';
  search.dispatch('input');
  const clearBtn = find(interactive, n => n.className === 'clear-search');
  assert.ok(clearBtn);
  clearBtn.dispatch('click');
  flushTimers();
  assert.equal(search.value, '');
  assert.equal(findAll(interactive, n => n.tagName === 'ARTICLE').length, data.routes.length);

  // Copy button sets Copied state without disabling, then resets cleanly.
  const flushMicrotasks = () => new Promise(resolve => setImmediate(resolve));
  const defaultArticle = document.getElementById('choice-' + data.default_route);
  const assessDetail = find(defaultArticle, n => n.dataset.actionScope === 'assess');
  const copyBtn = find(assessDetail, n => n.tagName === 'BUTTON');
  const expectedText = find(assessDetail, n => n.tagName === 'PRE').textContent;
  assert.ok(copyBtn.attributes['aria-describedby']);
  copyBtn.dispatch('click');
  await flushMicrotasks();
  assert.equal(lastCopied, expectedText);
  assert.equal(copyBtn.textContent, 'Copied');
  assert.equal(copyBtn.attributes['data-copied'], 'true');
  assert.equal(copyBtn.disabled, false);
  assert.equal(status.textContent, 'Copied. Sending the request authorizes its stated scope.');
  flushTimers();
  assert.equal(copyBtn.textContent, 'Copy request');
  assert.equal(copyBtn.attributes['data-copied'], undefined);

  // Clipboard denial shows failure feedback and focuses the <pre> text.
  clipboardMode = 'fail';
  copyBtn.dispatch('click');
  await flushMicrotasks();
  assert.equal(copyBtn.textContent, 'Copy failed');
  assert.equal(copyBtn.attributes['data-failed'], 'true');
  assert.equal(activeElement, find(assessDetail, n => n.tagName === 'PRE'));
  assert.equal(status.textContent, 'Clipboard unavailable. Select and copy the request text above.');
  flushTimers();
  assert.equal(copyBtn.textContent, 'Copy request');
  assert.equal(copyBtn.attributes['data-failed'], undefined);
})().catch(err => {
  console.error(err);
  process.exit(1);
});
"""
        result = subprocess.run(
            [node, '-e', program, str(ROOT / 'scripts/discovery-ui.js'), str(ROOT / 'scripts/discovery-search.js')],
            input=json.dumps(data), text=True, capture_output=True, check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)


if __name__ == '__main__':
    unittest.main()
