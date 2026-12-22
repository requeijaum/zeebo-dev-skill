---
okf_version: "0.3"
title: Zeebo Dev Skill
description: "Compiled knowledge and method for development, emulation, reverse engineering and porting on Zeebo/BREW 4.0.2."
license: CC-BY-4.0
---

# Zeebo Dev Skill

This repository is both an **agent skill** (Claude Code, Hermes, Codex) and a navigable
**OKF v0.3 bundle**. Start with `SKILL.md` if you are going to execute a task; read the
concepts below on demand.

# Skill

* [SKILL.md](SKILL.md) — entry skill: rules, recipes, pitfalls and routing to the references.

# References (OKF concepts)

## Fundamentals

* [Platform](references/platform.md) — Zeebo hardware facts, BREW execution model, ABI, memory and file formats.
* [Emulators](references/emulators.md) — HLE vs LLE comparison, Zeebx architecture, CPU backends, determinism and release.

## Building and porting

* [Toolchain](references/toolchain-mod.md) — BREW SDKs, `.mod` build/packaging recipe, `.mif`, ZSDK, elf2mod/cifc and Ghidra.
* [Native ports](references/native-ports.md) — Method for porting games/decomps to an ARM11 `.mod`: milestones M0/M1, audio, memory, coroutines and gates.
* [Audio, video and assets](references/audio-video-assets.md) — Codecs and `IMedia`, MIDI/SoundFont/offload, GLES/ATITC, FMV video and asset optimization for the 1 GB NAND.

## Input and investigation

* [HID controllers](references/hid-controllers.md) — IHID, `hid_devices.cfg`, official controller VID/PIDs, Dragon/Z-Pad on Linux, and the real Boomerang.
* [Reverse engineering](references/reverse-engineering.md) — ABI/vtables, firmware 1.1.2 ROMFS/XIP, LLE, Ghidra, shell behavior, and `zeebo-wiki` rules.

## Quality and method

* [Evidence and provenance](references/testing-provenance.md) — Evidence ladder, determinism, licenses/provenance, build environment and Git/PR discipline.

## Onboarding and maintenance

* [Coverage and first day](references/coverage-and-start.md) — Map of what this bundle covers, what is still missing, and starter commands to build and test Zeebx.

# Governance and navigation

* [AGENTS.md](AGENTS.md) — wiki maintenance schema and operations (ingest, query, lint, write gates).
* [README.md](README.md) — installation as a skill and repository overview.
* [CONTRIBUTING.md](CONTRIBUTING.md) — contribution flow, gates and provenance rules.
* [NOTICE.md](NOTICE.md) — provenance, proprietary/open source materials and license limits.
* [log.md](log.md) — chronological history of bundle changes.
* [references/index.md](references/index.md) — index of the `references/` folder.
* [LICENSE-CC-BY-4.0.txt](LICENSE-CC-BY-4.0.txt) — CC-BY-4.0 license of the documentation content.
* [LICENSE](LICENSE) — MIT license of this repo's scripts, tests, and automation.
* [zeebo-wiki](https://github.com/requeijaum/zeebo-wiki) — companion platform/firmware wiki.
