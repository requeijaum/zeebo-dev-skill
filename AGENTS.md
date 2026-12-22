# AGENTS.md — maintaining the Zeebo Dev Skill bundle

This file is the wiki **schema** in the LLM-wiki sense: it tells an agent how knowledge is
organized and how ingest, query and lint must work. It also coexists with the Hermes Agent
skill standard (`SKILL.md`). Read `SKILL.md` before executing a task; read this file before
editing the knowledge.

## Layers

- **Immutable sources**: the original documents live outside this repository — project
  checkouts (`zeebx-emu`, `zeebx-core`, `zeebo-lle`, `zeebo-wiki`, ports, ZSDK), firmware
  dumps/measurements and public documentation. Do not edit a source to “fix” the wiki; the
  source is the truth and the wiki is the compiled summary.
- **Compiled wiki**: the concepts in `references/*.md` (plus `SKILL.md`, which is the entry
  skill and is not an OKF concept). Each concept has YAML frontmatter and a Markdown body.
- **Navigation**: `index.md` (root) and `references/index.md` are the progressive-disclosure
  catalogs; `log.md` is the chronological history; `README.md` explains installation;
  `scripts/okf_lint.py` is the structural gate.
- **No local `raw/`**: sources are external and cited in `sources`. If raw copies are ever
  added, put them in `raw/` and treat them as immutable; never edit them.

## Concept metadata (OKF v0.3 + this bundle's profile)

Required on every concept:

```yaml
type: Reference          # or Playbook; free string, no central registry
title: Short title
description: One sentence about what the concept answers.
tags: [zeebo, brew, ...]
status: stable           # draft | stable | deprecated (in this repo: draft until human review)
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: external-source
    resource: https://...   # absolute URL, path in the bundle or scope descriptor
    title: Human-readable label
```

Optional fields and rules:

- `sources`: each entry needs `resource`; `id` is effectively required when the body cites the
  source. To attribute a specific claim, use a Markdown footnote whose label equals the `id`
  (`...[^external-source]` + `[^external-source]: Title`). If you cite an `id`, it must exist in
  `sources`.
- `generated.at` changes on a significant content edit; not on a formatting fix.
- `verified`: only the **human** who reviewed should write
  `verified: { by: "human:<reviewer-id>", at: "..." }` (or a list). An agent does not declare
  human review. Without `verified`, the concept stays in the unverified tier — and that is
  honest.
- `status`: use `draft` for a draft not yet reviewed, `stable` for knowledge ready for
  consumption, `deprecated` + `superseded_by` when retiring/moving a concept (keep the old
  file as a stub).
- `stale_after`: only use it when there is a real review date; do not invent a TTL.
- `type`: keep this bundle's vocabulary small (`Reference`, `Playbook`; use
  `Attested Computation` only if there is executable computation with an attester).

## Links and reserved files

- Links between concepts are relative Markdown (`[Toolchain](toolchain-mod.md)`) or from the
  bundle root (`[/references/platform.md](/references/platform.md)`). External links may be
  absolute URLs. Do not use `[[...]]` wikilinks in the bundle (not OKF).
- `index.md` and `log.md` are reserved in any directory; never use these names for a concept.
  A subfolder `index.md` carries no frontmatter; the root one carries only bundle metadata
  (`okf_version`, `title`, `description`, `license`, extension keys).
- `SKILL.md`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `NOTICE.md`, and `CONTRIBUTING.md` are
  documentation, not OKF concepts (they have no `type`); the consumer should ignore them as
  concepts, but they remain valid in the repository.
- `.md` content that is not a concept, when it has no frontmatter, is accepted and ignored;
  even so, this repo's lint validates its links to catch broken links.

## Operations

### Ingest (add/compile knowledge)

1. Read the new source and identify which `references/` concepts are affected; one new fact
   may touch several (e.g. a HID finding touches `hid-controllers.md` and
   `native-ports.md`).
2. Update the affected concepts surgically; add the source's `id`/`resource` to `sources` and
   use a footnote for the specific claim. If the source contradicts an existing claim, **do
   not delete silently**: record the contradiction and the evidence (or mark the passage as
   unresolved) until a primary source or the human owner decides.
3. If the new knowledge deserves its own page (a subject that does not fit an existing
   concept), create `references/<slug>.md` with complete frontmatter, add links in related
   concepts, and register the page in both `index.md` files.
4. Update `log.md` with an entry at the date (most recent first): `* **Ingest**: ...` or
   `* **Update**: ...`. Run `python3 scripts/okf_lint.py`.
5. If a file is renamed, keep a `status: deprecated` stub at the old path with
   `superseded_by`, so links don't break. Do not rewrite history without authorization.

### Query (answer using the wiki)

1. Read `index.md` / `references/index.md` before opening documents; choose the concept by its
   `description` and open only the relevant ones.
2. Answer with links to the concepts and, when the question requires current state (branch,
   tests, numbers), check the target project's checkout — do not answer from memory.
3. If the answer produces a durable synthesis that is not in the wiki, propose/add a new
   concept or section with a source and a log entry; do not leave knowledge only in the chat.

### Lint (periodic audit)

1. Run `python3 scripts/okf_lint.py` (or `python3 -m pip install pyyaml` if the environment
   lacks PyYAML). It validates frontmatter, `type`, provenance fields, relative links,
   indexes, the log and the skill frontmatter.
2. Do the semantic review: are there contradictory claims? concepts without a source? orphan
   or unlinked pages? “stable” claims that are actually “not measured”? verification dates
   older than an edit?
3. Fix with small commits; record the lint in `log.md` if it changed content.

## Writing and safety rules

- Language: English, keeping Portuguese names and identifiers when they are the real identifier.
  Direct sentences; a claim comes with a measurement/source or is marked as hypothesis/not
  measured. The companion platform wiki is [zeebo-wiki](https://github.com/requeijaum/zeebo-wiki):
  cite it where the firmware/platform evidence lives.
- Keep the “why, not just what” style; do not turn the wiki into marketing.
- **Write gates**:
  - do not commit ROMs, firmware, dumps, OEM executables, game images, proprietary SDK
    headers/excerpts, tokens, passwords, keys, internal IPs or personal machine paths;
  - do not copy code between incompatible licenses; when adding a new fact, prefer a summary
    and a link to the source over pasting long third-party blocks;
  - a destructive change (deleting a concept, renaming, changing `status` to `deprecated`,
    changing the license) requires an explicit request or human review;
  - `verified` by `human:` only after real human reading.
- Do not change `SKILL.md` in a way that breaks the Hermes standard: `description` ≤60
  characters, one sentence ending in a period, lowercase `name` with hyphens; keep the
  sections `When to Use`/`Prerequisites`/`How to Run`/`Quick Reference`/`Procedure`/`Pitfalls`/
  `Verification`. Keep `SKILL.md` under 500 lines; detail goes to `references/`.
- The repository is public: **documentation is CC-BY-4.0** and **scripts/tests/automation are
  MIT**. Treat every commit as publishable and check the license/provenance rules in
  `NOTICE.md`.

## Verification before finishing an edit

```bash
python3 scripts/okf_lint.py
python3 -m unittest discover -s tests -v
# official OKF v0.3 validator (requires cloning open-knowledge-format/open-knowledge-format):
python3 /path/to/open-knowledge-format/skills/okf-generate/scripts/validate.py .
git diff --check
git status --short
```

The repo's lint is a **profile** (stricter on fields and weaker than the official one on some
rules); CI runs both. W120 for documentation/skill files (`README.md`, `AGENTS.md`,
`CLAUDE.md`, `SKILL.md`, `NOTICE.md`, `CONTRIBUTING.md`) is expected. The lint must exit with
`0 errors` (warnings are reviewable). If `index.md` changed, check that all new concepts are
listed. If a concept changed significantly, update `generated.at` and remove/update a
`verified` that is older than the change (human review has to happen again).
