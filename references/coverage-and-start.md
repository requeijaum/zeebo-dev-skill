---
type: Reference
title: Coverage, gaps and first day
description: "Map of what this bundle covers, what is still missing, and starter commands to build and test Zeebx."
tags: [zeebo, coverage, onboarding, quickstart, gaps]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:08:03Z" }
sources:
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: AGENTS.md, ARCHITECTURE.md and docs"
  - id: zeebx-core
    resource: https://github.com/ZeebxTeam/zeebx-core
    title: "Zeebx core library"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
  - id: project-measurements
    resource: "scope: project build/test commands and measurements (2026)"
    title: "Project build/test notes"
---

# Coverage, gaps and first day

This concept states what the skill covers today, what it does **not** cover, and how a new
colleague starts working on Zeebx without rediscovering the basic commands. The build commands are
examples from the current Zeebx checkout[^zeebx-emu]; confirm them in your checkout's `AGENTS.md`.
For deeper platform/firmware evidence, the companion wiki is
[zeebo-wiki](https://github.com/requeijaum/zeebo-wiki)[^zeebo-wiki].

## Current coverage

| Subject | Main concept | Note |
|---|---|---|
| Hardware, BREW 4.0.2, ABI, memory, formats | [Platform](platform.md) | guide, dumps, SDK and Zeebx docs |
| HLE vs LLE, Zeebx architecture, CPU, determinism | [Emulators](emulators.md) | includes save state, cache, Libretro and release notes |
| SDK/toolchain, `.mod`/`.mif`, ZSDK, Ghidra | [Toolchain](toolchain-mod.md) | build and RE recipes |
| Native port/decomp, M0/M1, coroutines, CNK | [Native ports](native-ports.md) | already includes SH-4/FTRV and ZSDK/Lua |
| Codecs, `IMedia`, MIDI/soundfont/offload, GLES/ATITC, assets | [Audio, video and assets](audio-video-assets.md) | focus on ARM11/QDSP-5/NAND; includes MIDI synthesis offload |
| IHID, Dragon/Z-Pad/Boomerang | [HID controllers](hid-controllers.md) | guest and Linux host |
| Firmware 1.1.2, vtables, ROMFS/XIP, `zeebo-wiki` | [Reverse engineering](reverse-engineering.md) | addresses are from firmware 1.1.2 |
| Evidence, licenses, Git/PR | [Evidence and provenance](testing-provenance.md) | measurement and provenance rules |
| Repo provenance/license | [NOTICE.md](../NOTICE.md) | proprietary SDK vs open source |

## Known gaps

- Builds/tests of the **Android, iOS and Switch** frontends (the text mentions the frontends
  but not their build flows and verification tools); the Libretro core is covered in
  [Emulators](emulators.md).
- **Distribution optimization** tools (profile/size profiles, localization of assets, atlas
  work, `pack_enand` scripts).
- **Network/store** details of the Z-Wheel and shell reimplementation beyond the applet behavior
  described in [Reverse engineering](reverse-engineering.md).
- **Physical Z-Pad** `1a5c:3033` on a Linux host, two simultaneous controllers, rumble and
  Windows/macOS backends — remain unmeasured.
- Validation on **real hardware** of everything that is currently an HLE conclusion (heap, QDSP-5,
  Adreno 130, physical IHID, NAND).
- A recorded human review (`verified`) and a "similarity pass" against the proprietary SDK
  have not been done yet.

## First day on Zeebx (reference commands)

The commands below come from Zeebx's public `AGENTS.md`[^zeebx-emu] and may change; check the
current checkout before running. Output paths are under `target/release/` or in the build
directory the project chooses.

```bash
# tooling and build requirements
python3 ferramentas/prepara_build.py

# desktop frontends
cargo build --release --locked -p zeebx-standalone-egui
cargo build --release --locked -p zeebx-standalone-qt

# core and desktop frontend tests
cargo test --release --locked -p zeebx -p zeebx-standalone-egui -p zeebx-standalone-qt

# quick start without a window
timeout 60 ./target/release/zeebx controles

# headless + Libretro core
cargo build --release --locked -p zeebx-headless -p zeebx-libretro
python3 ferramentas/verifica_core.py target/release/libzeebx_libretro.so
```

- The main UI binary is `zeebx-qt` (Qt 6.4+); the egui `zeebx` is legacy.
- The controls command accepts `controles` and `controls` in recent versions; check
  `--help`/the checkout's code.
- Low-RAM machine: `CARGO_BUILD_JOBS=1`, `free -m` first, heavy builds on the working disk,
  not on `/` or `/tmp`.
- A code change is only proven when the relevant test/gate runs and its output is checked;
  "it compiled" is not a substitute for a test.

## How to contribute coverage

1. Read [AGENTS.md](../AGENTS.md) and pick a concept from `references/`.
2. If the new topic does not fit an existing concept, create another with complete OKF frontmatter,
   cross-links, verifiable sources, an entry in both `index.md` files and a record in `log.md`.
3. Run `python3 scripts/okf_lint.py` and the official OKF validator before opening a PR.
4. If a fact is your own measurement with no public URL, use a `scope:` resource and state in the footnote
   how to reproduce it; do not invent a URL, commit or date.

[^zeebx-emu]: ZeebxTeam/zeebx-emu — `AGENTS.md`, `ARCHITECTURE.md`, `docs/implementation/`,
    `docs/libretro/LIBRETRO_PLAN.md` and `ferramentas/`.
[^zeebo-wiki]: requeijaum/zeebo-wiki — platform/firmware notes; key constants were re-checked
    on 2026-12-22 against this wiki and `zeebo-lle`, plus a direct read of `1.1.2_APPS.bin`:
    178 ConstFile entries, 26 `.mod` entries (20 unique paths, all `prefix_size = 8`), and a
    200-slot `AEEHelperFuncs` table (191 nonzero). Boomerang activation bytes are from the
    local captures recorded in [HID controllers](hid-controllers.md).
