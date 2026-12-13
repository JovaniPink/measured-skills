# Evidence for the distribution map

Review date 2026-12-10. The [map](README.md) covers the public repository
at [this source revision](https://github.com/JovaniPink/measured-skills/tree/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f).
The method was read-only inspection of tracked files. No local changes,
installed clients or running services were inspected for this model.

## Implemented relationships

The Git blob IDs identify the file contents read at that revision. The line
ranges below refer to those exact files. Use the IDs to detect a changed
input even when a path stays the same.

| ID | Repository path | Git blob ID |
| --- | --- | --- |
| MS-01 | `scripts/cataloglib.py` | `2c2560dd4e4611aa3f688e80cf1cd23e7686d489` |
| MS-02 | `scripts/build_distributions.py` | `bf561fb83848b5db7fc8c03f5275bac227659f5c` |
| MS-03 | `scripts/package_claude_ai.py` | `78c453bdd9eb40074c8cdd646407f87c8ae918e4` |
| MS-04 | `scripts/discovery.py` | `d1ce166b2ee9474cfdc2025b355c18ad5ebdf925` |
| MS-05 | `scripts/check_generated.py` | `a2cf21cef40cfb8f7ce1204f3f0061459c18d764` |
| MS-06 | `scripts/validate.py` | `099285e676828a15fcd4c5786cae5c557d211547` |
| MS-07 | `scripts/build_release_manifest.py` | `3a1cab4b65e8d8f21a619b4c0fc004263c708776` |
| MS-08 | `scripts/validate_catalog.py` | `1d08e1cef064232087bfc632dfb65f69de651e4f` |

- **MS-01** `read_skill_metadata`, `skill_names` and `skills_by_plugin`
  (58-106, 119-131) work with the module-level inventory. It enumerates
  immediate skill directories, excludes revoked names from the active set
  and groups active names by their declared plugin.
  A taxonomy row alone cannot add a skill to that set.
- **MS-02** `antigravity_groups` and `build` (148-151, 183-264, 311-316)
  filter explicit-only skills for Antigravity, copy skill files and optionally
  write marketplaces. Codex rewrites the prompt in `agents/openai.yaml`.
  Claude skips `agents/` and adds `disable-model-invocation: true` for an
  explicit-only skill, using the helper in MS-01.
- **MS-03** `package` (16-48) clears prior ZIPs and checksums, resolves the
  Claude pack from canonical metadata, requires the projected `SKILL.md` and
  archives the files under the skill name. It writes `SHA256SUMS` after the
  loop. File presence alone cannot prove a current projection.
- **MS-04** `input_hashes` and `build_data` (17-20, 194-199, 258-300) bind
  registry, catalog, implementation and skill inputs to a commit reachable
  from HEAD. With default verification, mismatched input hashes fail the build.
  `generated_files`, `check` and `main` (381-416) define, compare and write
  the outputs, including the index exception and reader guide.
- **MS-05** `check` (14-57) rebuilds in a temporary directory, compares
  plugin file hashes and checks marketplace text against rendered documents.
- **MS-06** `run` (20-36) requests package checks from MS-08 and collects
  discovery, boundary, generation, originality, evaluation and offline
  freshness checks. Unit tests have a separate command (P3).
- **MS-07** `artifact_inventory` and `build` (18-24, 41-99) require a clean
  checkout at the named source commit, check tracked paths and record SHA-256
  hashes for files, archives and trees. A tree digest covers the sorted map
  of relative file names to file hashes.
- **MS-08** `validate_provenance` (474-489) expects an entry for each
  enumerated skill. Manifest checks (1117-1242) compare the required path
  and kind inventory, source ancestry, source bytes and current bytes.

## Intended constraints and observed limits

| ID | Source at the review revision | Scope |
| --- | --- | --- |
| P1 | [Repository guidance](../../AGENTS.md) lines 3-10 and [incubator](../../incubator/README.md) lines 1-5 | Author in canonical files, regenerate client copies and keep experiments outside distribution. |
| P2 | [Release decision](../audits/release-decision-0.19.0.md) lines 3-22, 40-63 and 109-122 | During a freeze, keep plugin, ZIP and discovery bytes fixed. Only reviewed repins of the two named upstream records have an exception among covered files. Requalify affected packages after other covered changes. |
| P3 | [Contribution rules](../../CONTRIBUTING.md) lines 7-38 and [testing guide](../testing.md) | Record provenance and tests, account for changed files, preserve manifest ancestry and check the candidate. |

The [0.19.0 manifest](../../releases/0.19.0/manifest.json) names
`c5d1429e675eaced9dc0dc380a0a270753892ce0` as its artifact source.
The [November 27 checkpoint](../release-status.md) lines 13-31 reports a
separate discovery pin, `fe7220127bb9fd026629572ec052a84f988f48f4`, and
a dated command-line lifecycle rehearsal. Those observations apply to the
recorded packages and environment. They establish no behavior for the
proposed candidates. Actual invocation, task outcomes and support on other
versions remain unknown for this review.

## Refresh record

Initial inspection retained the five prototype IDs and refined the direct
authoring-to-build path with the discovery index and archive dependencies.
No earlier runtime observation was carried forward as a current result.

When updating the map, record the old and new revisions, changed paths
and hashes, affected IDs, retained claims, unresolved discrepancies and
the date of review. Recheck downstream copies after a generator or policy
change. Revisit release claims when their evidence or scope changes. A
rename can retain its ID when the responsibility and connections still
match. When an implementation conflicts with an approved constraint, keep
both claims and refer the discrepancy to the decision owner.
