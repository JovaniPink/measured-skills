# How a route edit can reach a ZIP

The chooser builds a guide inside a skill. The plugin builder copies that guide
into the Claude tree. The ZIP builder reads the copy. Changing a route label
can therefore change an archive even if no one edits the skill instructions.

[Source at 8f13c329](https://github.com/JovaniPink/measured-skills/tree/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f) | [System context](#system-context) | [Containers](#containers) | [Components](#components) | [File comparison](#file-comparison)

These C4 views follow one path through Measured Skills. Boxes name roles and
technology. CLI means command-line program. Arrows read from source to target.
Numbers identify the evidence rows in each view. Only the container view
follows an ordered file path. None of the views records a running client.

## System context

**Who supplies the workflow?** The repository produces packs. Engineers decide which entries to use in their own clients.

Scope - Measured Skills.

```mermaid
flowchart TD
  N0["Maintainer (Person) - Authors workflows"]
  N1["Measured Skills (System) - Builds reusable skill packs"]
  N2["Assistant client (External system) - Loads installed packs"]
  N3["Engineer (Person) - Chooses a workflow"]
  N0 -->|"1. Authors skills"| N1
  N1 -->|"2. Supplies packs"| N2
  N3 -->|"3. Selects a skill"| N2
```

| Relationship | Evidence | Next check |
| --- | --- | --- |
| 1. Maintainer to Measured Skills | Maintainers edit the original skill and regenerate its client copies. A change to a generated file alone can disappear on the next build. [CONTRIBUTING.md#L3-L14](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/CONTRIBUTING.md#L3-L14) | Find the input that owns the change before editing a plugin. |
| 2. Measured Skills to Assistant client | The project prepares separate plugin trees. Codex and Claude Code get the full set. Antigravity excludes explicit-only entries at this revision. [README.md#L73-L83](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/README.md#L73-L83) [build_distributions.py#L254-L260](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L254-L260) | Check the target client and the invocation policy before reporting a missing skill. |
| 3. Engineer to Assistant client | The engineer checks the installed entry and asks the client to use it. A copied request also works without installation. [README.md#L81-L87](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/README.md#L81-L87) [README.md#L3-L6](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/README.md#L3-L6) | Confirm the selected entry and the reference it read. A package alone cannot prove either. |

## Containers

**How can a route edit reach a ZIP?** Follow a route label through three Python command-line programs and four file stores. Each arrow follows data. Each program runs separately.

Scope - Measured Skills.

```mermaid
flowchart TD
  N0["Route registry (Container / JSON files) - Defines tasks and routes"]
  N1["Discovery (Container / Python CLI) - Builds the chooser"]
  N2["Workflow index (Container / Markdown file) - Lists routes inside a skill"]
  N3["Plugin builder (Container / Python CLI) - Applies client rules"]
  N4["Claude copy (Container / Local files) - Holds packaged skill files"]
  N5["ZIP builder (Container / Python CLI) - Packs each active skill"]
  N6["Skill archives (Container / ZIP files) - Stores one ZIP per skill"]
  N0 -->|"1. Feeds routes"| N1
  N1 -->|"2. Writes index"| N2
  N2 -->|"3. Feeds index"| N3
  N3 -->|"4. Writes copy"| N4
  N4 -->|"5. Feeds files"| N5
  N5 -->|"6. Writes ZIP"| N6
```

| Relationship | Evidence | Next check |
| --- | --- | --- |
| 1. Route registry to Discovery | Discovery reads the workflow registry. The first route label, Finish existing work, becomes a heading in the bundled guide. [discovery.py#L258-L271](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L258-L271) [discovery.py#L17-L20](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L17-L20) [discovery.py#L310-L314](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L310-L314) [workflows.json#L55-L57](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/catalog/workflows.json#L55-L57) | Check the pinned workflow registry and the heading in the rendered index. |
| 2. Discovery to Workflow index | Discovery generates workflow-index.md inside the choose-workflow skill. It excludes that one output from its own input hashes. [discovery.py#L381-L385](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L381-L385) [discovery.py#L17-L20](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L17-L20) [discovery.py#L194-L199](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L194-L199) [discovery.py#L410-L414](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L410-L414) [workflow-index.md#L41-L43](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/skills/choose-workflow/references/workflow-index.md#L41-L43) | Regenerate from the reviewed inputs. A manual edit to the index can disappear. |
| 3. Workflow index to Plugin builder | The generated index sits under references. The plugin builder copies that folder with the skill even when the authored instructions stay the same. [build_distributions.py#L195-L211](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L195-L211) [build_distributions.py#L253-L260](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L253-L260) [discovery.py#L17-L20](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/discovery.py#L17-L20) [SKILL.md#L21-L26](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/skills/choose-workflow/SKILL.md#L21-L26) | Compare the bundled index with its copy in the Claude plugin. |
| 4. Plugin builder to Claude copy | The Claude writer skips the agents folder. It copies the references folder and applies an invocation control to explicit-only instructions. [build_distributions.py#L195-L211](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L195-L211) [build_distributions.py#L249-L260](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L249-L260) [workflow-index.md#L41-L43](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/plugins/claude/measured-workflows/skills/choose-workflow/references/workflow-index.md#L41-L43) | Check the emitted files for this client. A different client can have different contents. |
| 5. Claude copy to ZIP builder | Packaging reads the Claude plugin tree. A stale copy can send an older index into a new ZIP. [package_claude_ai.py#L32-L38](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/package_claude_ai.py#L32-L38) | Compare the projected skill files before relying on a freshly built archive. |
| 6. ZIP builder to Skill archives | The packager writes each skill file into the ZIP, then hashes the archives. A changed index can change the ZIP checksum. [package_claude_ai.py#L39-L47](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/package_claude_ai.py#L39-L47) | Compare the index inside the ZIP and its checksum. An archive cannot establish upload or use. |

## Components

**Which part decides what gets copied?** Inside the Python plugin builder, the build loop calls three helpers. These arrows show calls. The two writers are separate branches.

Scope - Plugin builder.

```mermaid
flowchart TD
  N0["Build loop (Component / Python) - Routes each skill by client"]
  N1["Pack selector (Component / Python) - Groups active skills"]
  N2["Codex writer (Component / Python) - Namespaces prompts"]
  N3["Claude writer (Component / Python) - Applies invocation rules"]
  N0 -->|"1. Groups skills"| N1
  N0 -->|"2. Calls Codex writer"| N2
  N0 -->|"3. Calls Claude writer"| N3
```

| Relationship | Evidence | Next check |
| --- | --- | --- |
| 1. Build loop to Pack selector | The build loop requests the active skills grouped by pack. The catalog helper gets the pack from skill metadata. [build_distributions.py#L233-L238](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L233-L238) [cataloglib.py#L101-L106](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/cataloglib.py#L101-L106) [cataloglib.py#L119-L123](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/cataloglib.py#L119-L123) | Check the active list and the declared pack if an entry is missing. |
| 2. Build loop to Codex writer | The Codex writer copies the skill and qualifies its prompt with the pack name. [build_distributions.py#L183-L192](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L183-L192) [build_distributions.py#L253-L258](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L253-L258) | Compare agents/openai.yaml in the source and the Codex copy. |
| 3. Build loop to Claude writer | The build loop passes the invocation policy to the Claude writer. It reuses that helper for eligible Antigravity entries. [build_distributions.py#L253-L260](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L253-L260) [build_distributions.py#L195-L211](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L195-L211) [build_distributions.py#L148-L150](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/scripts/build_distributions.py#L148-L150) | Check the explicit-only condition before treating an omitted Antigravity entry as a defect. |

## File comparison

The [generated index](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/skills/choose-workflow/references/workflow-index.md), the [Claude copy](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/plugins/claude/measured-workflows/skills/choose-workflow/references/workflow-index.md) and
`choose-workflow/references/workflow-index.md` in the [archive](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/dist/claude-ai/choose-workflow-0.19.0.zip)
contain the same 93,011 bytes at this revision.

- Index SHA-256 `1966e6f055a6e5d2785c3d88c0a42be471cb245acb8bdd92385bbd95601c45eb`
- [ZIP SHA-256](https://github.com/JovaniPink/measured-skills/blob/8f13c329e2f36e4fa8270d1803cee1b6daa13f1f/dist/claude-ai/SHA256SUMS#L9-L9) `106f94182231d99ff62d980b9cda0cd85739073b0b88b7d6e39e86881f8402bb`

This checks the committed files. Upload, selection and use remain unverified.
See [how to repeat the checks](README.md#check-the-walkthrough).
