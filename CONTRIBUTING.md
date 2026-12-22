# Contributing

Thank you for contributing to the Zeebo Dev Skill. This repository is both an agent skill
(Claude Code, Hermes, Codex) and an OKF v0.3 bundle; read `SKILL.md` to execute a task and
`AGENTS.md` to understand the wiki's schema and operations.

## Before editing

1. Read `AGENTS.md` (writing rules, write gates, ingest/query/lint operations) and
   `index.md` (concept map).
2. Install the lint dependencies: Python 3 + PyYAML (`python3 -m pip install pyyaml`).
3. Do not include ROMs, firmware, dumps, OEM binaries, images, proprietary SDK
   headers/excerpts, tokens, passwords, personal data or machine paths. Read `NOTICE.md`.
4. Do not copy code from projects with an incompatible license; for facts, summarize and
   record the source in `sources`, with a footnote when it is a specific claim.

## Contribution flow

1. Update the affected concept surgically; preserve what you don't understand.
2. If the topic deserves its own page, create `references/<slug>.md` with complete OKF
   frontmatter (`type`, `title`, `description`, `tags`, `status`, `generated`, `sources`),
   related links and sources.
3. Update `index.md`, `references/index.md` and `log.md` (most recent date first).
4. Update `generated.at` if the content changed meaning; do not fill in `verified` without a
   real human review (`human:<id>`).
5. Run the gates:

```bash
python3 scripts/okf_lint.py
# official OKF v0.3 validator (requires cloning open-knowledge-format/open-knowledge-format):
python3 /path/to/open-knowledge-format/skills/okf-generate/scripts/validate.py .
git diff --check
```

6. By contributing documentation you agree to license it under **CC-BY-4.0**; code, scripts,
   and tests remain **MIT**. See `NOTICE.md`. Open a PR explaining what changed, the source,
   and what was not measured. CI runs the bundle-profile lint and the official validator;
   W120 warnings for `README.md`, `AGENTS.md`, `CLAUDE.md`, `SKILL.md`, `NOTICE.md`, and
   `CONTRIBUTING.md` are expected (they are documentation, not OKF concepts).

## Scope questions

- The repo mixes general Zeebo/BREW knowledge with examples from our ports and from Zeebx.
  When adding a recipe specific to a checkout, state the exact project and path; do not make
  the reader assume that file exists in this repository.
- If a fact is a local measurement, with no public URL, use `resource: "scope: ..."` in
  `sources` and explain in the footnote how to reproduce it.
- License/provenance discussions must go through a responsible person; see `NOTICE.md`.

## Code of conduct

Be direct and respectful. Prefer evidence to opinion, and “not measured” to a rounded-off
claim. Do not disclose third-party data without permission.
