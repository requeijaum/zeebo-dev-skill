# Zeebo Dev Skill

A skill for coding agents (Claude Code, Codex, Hermes, and derivatives) and a pocket guide for
anyone starting out with the **Zeebo** and **Qualcomm BREW 4.0.2**.

The idea is to gather in one place what we learned building emulators, native ports, BREW mods,
asset tools, and controller capture: platform facts, recipes that work, pitfalls that cost
hours, and the evidence discipline of this kind of project.

> This is a skill of **knowledge and method**, not a code dump. The code, build scripts, and
> current state live in each project repository. When the skill and the current checkout
> disagree, trust the checkout and update the skill.

## What is here

- `SKILL.md` — the skill itself (Hermes/Claude format: short description, standardized
  sections, and routing to the references). Start with it.
- `index.md` — OKF v0.3 catalog of the bundle, with a description of each concept (progressive
  disclosure: read the index before opening pages).
- `references/*.md` — OKF concepts: each file has frontmatter (`type`, `title`,
  `description`, `tags`, `status`, `generated`, `sources`), footnotes, and cross-links; they
  are `status: draft` until human review (`verified`).
  - `references/platform.md` — hardware, BREW 4.0.2, ABI/vtables, memory, and formats.
  - `references/emulators.md` — HLE × LLE, Zeebx architecture, CPU backends, and determinism.
  - `references/toolchain-mod.md` — ARM/BREW, `elf2mod`, `cifc`, SDKs, Ghidra, and packaging.
  - `references/native-ports.md` — native port of games/decomps, M0/M1, memory, coroutines, CNK.
  - `references/audio-video-assets.md` — audio, MIDI, video, GLES/ATITC, and asset optimization.
  - `references/hid-controllers.md` — IHID, `hid_devices.cfg`, Dragon, Z-Pad, and Boomerang.
  - `references/reverse-engineering.md` — Ghidra, strings, ROMFS/XIP, LLE, and `zeebo-wiki`.
  - `references/testing-provenance.md` — evidence, tests, determinism, licenses, and PRs.
  - `references/coverage-and-start.md` — coverage, gaps, and first day on Zeebx.
- `AGENTS.md` — the bundle's LLM-wiki schema: source/wiki layers, frontmatter, links,
  ingest/query/lint operations, and write gates for agents that maintain the knowledge.
- `CONTRIBUTING.md` — contribution flow, gates, and provenance rules.
- `CLAUDE.md` — short pointer to `SKILL.md`/`AGENTS.md`/`index.md` in Claude Code.
- `NOTICE.md` — provenance: proprietary SDK, open-source projects, and the limits of the
  documentation (CC-BY-4.0) and script (MIT) licenses.
- `LICENSE-CC-BY-4.0.txt` — CC-BY-4.0 license for the documentation content.
- `LICENSE` — MIT license for the original scripts, tests, and automation.
- `log.md` — chronological history of wiki changes (LLM-wiki standard format).
- `scripts/okf_lint.py` — bundle profile lint (stricter than OKF in some fields;
  does not replace the official validator): frontmatter, actors, sources, relative links,
  indexes, log, and Hermes frontmatter/skill.
- `tests/test_okf_lint.py` — unit tests for the lint.
- `.github/workflows/okf.yml` — CI: profile lint, lint tests, and the official OKF v0.3
  validator pinned by commit.

## Installation

### Claude Code

Clone the repository as a user (or project) skill:

```bash
# global skill
git clone git@github.com:requeijaum/zeebo-dev-skill.git ~/.claude/skills/zeebo-dev

# or inside a project
git clone git@github.com:requeijaum/zeebo-dev-skill.git .claude/skills/zeebo-dev
```

Claude Code discovers `~/.claude/skills/<name>/SKILL.md` automatically; the files in
`references/` are loaded on demand. If you prefer not to clone, copy the folder to
`~/.claude/skills/zeebo-dev/`.

### Hermes / other agents

Put the folder (or a symlink) in a skills directory, for example:

```bash
ln -s "$HOME/projects/zeebo-dev-skill" \
  "$HOME/.hermes/skills/project-specific/zeebo-dev"
```

For any other agent that reads `SKILL.md` by convention, clone the repo and point the
tool at the folder. If the agent has no skill support, `SKILL.md` is still a good entry
guide: read it in full, then consult `references/` according to the topic.

## How to use

1. Read `SKILL.md` before touching code.
2. To navigate as a wiki/OKF: open `index.md` (or `references/index.md`), pick the concept
   by its `description`, and open only the relevant file (e.g. `references/hid-controllers.md`
   for a USB controller; `references/toolchain-mod.md` to build a `.mod`).
3. Confirm the current state in the target repository: `git status`, branch, docs, and tests.
4. Before contributing, run `python3 scripts/okf_lint.py` and
   `python3 -m unittest discover -s tests -v` (install `pyyaml` if the environment lacks it). CI
   also runs the official OKF v0.3 validator; the local lint is a profile stricter in some
   fields, but does not replace the official one.
5. If you discover something the skill did not know or that changed, follow `AGENTS.md`: update
   the affected concept, `sources`, links, the indexes, and record it in `log.md` in the same PR.

### Why OKF + LLM-wiki?

The repository started as a static skill, but the **LLM-wiki** pattern (immutable sources →
compiled wiki → schema/operations) and the **Open Knowledge Format v0.3** (Markdown + YAML
frontmatter with `type`, `sources`, `generated`, `verified`, `status`, `index.md`/`log.md`)
make the knowledge queryable and maintainable by any agent, not just the author. Therefore:

- `references/*.md` are typed concepts, with sources and cross-links (the graph is navigable).
- `index.md` is the catalog for progressive disclosure; `log.md` is the history.
- `AGENTS.md` defines ingest/query/lint and write gates; `SKILL.md` remains the entry point
  for task execution and follows the Hermes/Claude standard (description ≤60 characters,
  sections `When to Use`/`Prerequisites`/`How to Run`/`Quick Reference`/`Procedure`/`Pitfalls`/
  `Verification`).
- `sources` cites the real repositories/documents and the body uses footnotes on the main
  claims; `status: draft` stays until human review and `verified` is only filled in by human
  review (`human:<id>`) — agents do not declare human review.

## Principles

- **Provenance and license** before copying anything. Clean-room, no ROMs/firmware/dumps
  in git.
- **Claims come with measurements**: pixel, WAV, hash, log, memory. HLE is not hardware.
- **Not measured is not measured**: explicit gaps are better than a pretty impression.
- **Documentation in English**: the bundle is written in English, keeping Portuguese names
  and identifiers when they are the real identifier (for example Zeebx-specific paths or
  commit-style facts about the Portuguese repositories).

## Companion wiki

The platform notes live in [requeijaum/zeebo-wiki](https://github.com/requeijaum/zeebo-wiki)
(`zeebo-wiki`), which covers hardware, firmware 1.1.2, BREW/z33b0tek, USB, and the Z-Wheel from
the firmware side. This skill links to it and distills the parts that matter for emulation,
ports, mods, and reverse engineering; when a platform claim needs more evidence, start there
and follow the `sources` in the relevant concept.

## Contributing

Pull requests are welcome: factual corrections, better recipes, new references, and
pitfalls you paid to learn. Keep the style: direct sentences, ready-to-run commands,
evidence when available, and clearly mark what is HLE, what is hardware, and what has not yet
been measured.

Do not include in this repo:

- ROMs, firmware, NAND/RAM dumps, OEM executables, or game assets;
- tokens, keys, passwords, internal IPs, or personal machine paths;
- code copied from projects with an incompatible license.

## License

Documentation is **CC-BY-4.0** — see [LICENSE-CC-BY-4.0.txt](LICENSE-CC-BY-4.0.txt). The
original scripts, tests, and automation are **MIT** — see [LICENSE](LICENSE). The technical
facts were distilled from public documentation, our own measurements, proprietary
Zeebo/BREW SDK/documentation used only as reference, and compatible open-source projects;
there is no SDK, firmware, ROM, proprietary code, or game assets in this repo. Read
[NOTICE.md](NOTICE.md) for the separation between these licenses and third-party materials.
