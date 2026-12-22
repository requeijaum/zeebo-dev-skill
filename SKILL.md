---
name: zeebo-dev
description: Use when working on Zeebo/BREW emus, .mod, HID, ports, RE.
version: 0.1.0
author: Rafael Requião (requeijaum), Hermes Agent
license: CC-BY-4.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    category: project-specific
    tags: [Zeebo, BREW, emulation, reverse-engineering, porting]
    related_skills: [zeebo-hle-ecosystem, zeebo-brew-mod-decompile-rebuild, zeebo-hid-controller-support]
---

# Zeebo Dev Skill

Entry-point skill for working with the Zeebo and Qualcomm BREW 4.0.2: HLE/LLE emulation,
the `.mod`/`.mif` toolchain, native ports, audio/video/assets, USB HID controllers, and
reverse engineering. The detail lives in the concepts under `references/` (an OKF v0.3 bundle
navigable via `index.md`); this file is the router plus the rules that must not get lost. The
real branch/test state lives in the target project's checkout, not here. For deeper platform
and firmware evidence, use the companion wiki
[requeijaum/zeebo-wiki](https://github.com/requeijaum/zeebo-wiki) (`zeebo-wiki`).

## When to Use

- Use when working on `zeebx-emu`/`zeebx-core`, Zeebo HLE or LLE emulators, `.mod`/`.mif`,
  the BREW toolchain, game ports/decomps, audio/video/assets, USB HID controllers, firmware/ABI
  RE, or ecosystem docs/PRs.
- Use when a new teammate asks "where do I start", "does this run on the hardware?", "how do I
  build a `.mod`?" or "how do I test audio/input?" — the starter route is in
  [coverage-and-start.md](references/coverage-and-start.md).
- Do not use for consoles other than Zeebo/BREW (native PS1, PS2, Saturn, Dreamcast) or for
  generic Rust/C++ tasks unrelated to BREW.

## Prerequisites

- The target project's checkout and docs (`AGENTS.md`, `ARCHITECTURE.md`, `docs/`); confirm
  branch/remote and current state before citing any fact or number.
- Tools depending on the task: `git`, `gh`, `arm-none-eabi-*` and/or Rust; Qt 6.4+ for the Qt
  frontend; Wine for `elf2mod.exe`/`cifc.exe`; Ghidra 12.1 + JDK 21 for RE; Python 3 +
  PyYAML for the bundle lint.
- Shell examples here are mostly Linux (evdev, `/dev/hidraw`, qemu, Wine); on another OS adapt
  the commands. No ROMs, firmware, proprietary SDK, secrets, or personal paths in the diff;
  heavy builds go on the designated working disk.

## How to Run

- As a skill: clone the repo into `~/.claude/skills/zeebo-dev` (Claude Code) or create a
  symlink at `~/.hermes/skills/project-specific/zeebo-dev` (Hermes); see `README.md`.
- As a wiki/OKF: read `index.md` → pick the concept by its `description` → open only the
  relevant file in `references/`. Each concept has `sources`, cross-links, and `status`.
- Before editing: `git status --short`, `git branch -vv`; then run
  `python3 scripts/okf_lint.py` and, if available, the official OKF v0.3 validator (CI).
- To maintain the wiki: `AGENTS.md` defines the schema, ingest/query/lint, and write gates.

## Quick Reference

| I need... | Read |
|---|---|
| hardware, BREW, ABI/vtables, memory, formats | [references/platform.md](references/platform.md) |
| HLE × LLE, Zeebx architecture, CPU, determinism, Libretro/release | [references/emulators.md](references/emulators.md) |
| build/reverse `.mod`, `.mif`, SDKs, ZSDK, Ghidra | [references/toolchain-mod.md](references/toolchain-mod.md) |
| native port/decomp, M0/M1, coroutines, memory, CNK | [references/native-ports.md](references/native-ports.md) |
| audio/MIDI/offload, video, GLES/ATITC, asset optimization | [references/audio-video-assets.md](references/audio-video-assets.md) |
| IHID, `hid_devices.cfg`, Dragon/Z-Pad/Boomerang | [references/hid-controllers.md](references/hid-controllers.md) |
| firmware, ROMFS/XIP, LLE, Z-Wheel, `zeebo-wiki` | [references/reverse-engineering.md](references/reverse-engineering.md) |
| evidence, tests, licenses, Git/PR | [references/testing-provenance.md](references/testing-provenance.md) |
| coverage, gaps, first day on Zeebx | [references/coverage-and-start.md](references/coverage-and-start.md) |

Shell commands are examples; run them via `terminal`, adapting path/branch. Native Hermes
tools must be called by name (`read_file`, `search_files`, `terminal`, `patch`, etc.), not
through equivalent shell utilities.

## Procedure

### Non-negotiable rules

1. **Provenance and license.** Zeebx is GPL-2.0-or-later; Zeebulator GPLv3; Zeemu GPL-3.0;
   curupira MIT; ZSDK has no license file; the Zeebo/BREW SDK/documentation are proprietary
   and used only as reference. Do not copy code between incompatible licenses; do not
   redistribute SDK, firmware, ROMs, binaries, or OEM assets. This repo's documentation is
   CC-BY-4.0 and its scripts are MIT; see [NOTICE.md](NOTICE.md).
2. **Claims come with measurements.** "Compiles", "opens", and "returns 0" do not prove
   rendering, audio, input, or playability; prove it with pixels, WAV, log, hash, or memory.
   If you did not measure it, write "not measured".
3. **HLE is not hardware.** A result in the emulator is "in zeebx" until proven on the console;
   heap, QDSP-5, Adreno 130, physical IHID, and NAND are not exercised equally.
4. **Scope and Git.** No commit/push/PR unless asked; use your own branch/worktree; the user's
   checkout stays untouched. Do not touch secrets or history without authorization.
5. **Resources are part of the test.** BREW heap: **32 MiB with the `.mod` inside**; default
   stack 32 KiB; save documented up to 64 KiB in `/mod/<app>/udata/`. On a tight machine:
   `CARGO_BUILD_JOBS=1`, `free -m` beforehand, builds on the working disk (not `/`/`/tmp`).

### Platform on one screen

MSM7201A (ARM1136 ARMv6 @528 MHz + QDSP-5, Adreno 130, 128+32 MB RAM, 1 GB NAND) running
**BREW 4.0.2**; 640×480 RGB565 screen; input via `IHID`/`IHIDDevice` (two USB HID pads);
MIDI/wavetable, MP3, PCM, IMA ADPCM audio; GLES 1.0+ via EGL. The app is an event-driven `.mod`
(`AEEMod_Load`, `HandleEvent`, timers), with no `main()`/libc. **HLE** reimplements BREW and
intercepts vtables at sentinel addresses; **LLE** boots the real `1.1.2_APPS.bin` firmware.
The order of vtable slots is ABI. Detail: [platform.md](references/platform.md) and
[emulators.md](references/emulators.md).

### Route by task

- **Working on Zeebx/HLE**: read [emulators.md](references/emulators.md). Work in a worktree
  from `upstream/development` (`ZeebxTeam/zeebx-emu`), not the fork's `dev`. Beware of a
  `CARGO_TARGET_DIR` shared across worktrees (it may run the other checkout's binary);
  `zeebx run`/`bench` do not go through `Session`; an old save state overwrites the new `.mod`
  in RAM; compare runs with a warm extraction cache. More in
  [emulators.md](references/emulators.md) and [coverage-and-start.md](references/coverage-and-start.md).
- **Decompile/rebuild `.mod`**: read [toolchain-mod.md](references/toolchain-mod.md).
  A `.mod` is not an ELF; the first symbol in `.text` is `AEEMod_Load`; BREW SDK 4.0.2 SP19
  (not the MP SDK); `elf2mod`/`cifc` under Wine; in the `.cif` the dependency is the top-level
  `Dependencies { ... }` block, not `deps` inside `Applet`; `.mif` next to the `.mod` with the
  same ClassID. Validate new code on a clean boot.
- **Native port/decomp**: read [native-ports.md](references/native-ports.md). Prove M0
  (minimal applet), M1 (IFile/assets), and an audio probe before linking the game; keep
  upstream code separate from the platform layer; use a coroutine for blocking loops with
  BREW/GL only on the applet's stack; audit `sizeof` on the ARMv6 ABI before assuming the 32 MiB.
- **HID/controllers**: read [hid-controllers.md](references/hid-controllers.md). The guest sees
  `IHID::GetDeviceInfo` with VID/PID: Dragon `1eaa:0135`, Z-Pad `1a5c:3033`, Boomerang
  `15a2:0003`; the joystick type/UID is the same. On a Linux host the Dragon exposes
  `BTN_JOYSTICK..BTN_BASE6` (288–299) and needs an SDL mapping; a real Boomerang requires an
  activation report on hidraw. Physical Z-Pad and rumble remain not measured.
- **LLE/firmware/RE**: read [reverse-engineering.md](references/reverse-engineering.md). Before
  creating a shim, check whether the class is in the ROMFS/XIP (`forms.mod`, `widgets.mod`,
  `isql.mod`…); the measured law is `vtable index = SDK row + 2` for the title, except for
  widget/forms/btfe (`IDisplay` as SDK row + 1) — confirm by `(family, slot, LR)`;
  `CreateInstance` clears `*ppObj`, uses scratch per depth, and treats `rc == 0 && NULL` as a
  failure; `QueryInterface` returns a valid object + 0 or `NULL` + `ECLASSNOTSUPPORT`.
- **Audio/video/assets**: read [audio-video-assets.md](references/audio-video-assets.md).
  `SetMediaData`/`Play` returning success does not prove sound; capture WAV and compare;
  `MM_STATUS_DONE` with `nCmd == MM_CMD_SETMEDIAPARM` is not the end of the song;
  GLfixed/ATITC/upload alignment have their own rules; assets and NAND share the 1 GB.
- **Docs/PR/process**: read [testing-provenance.md](references/testing-provenance.md). PR body
  with Summary, real Verification, and "not measured"; in `workflow_dispatch` CI, "no checks"
  is not a failure; `gh pr edit` can fail silently, use REST and check the body.

## Pitfalls

- Treating a `.mod` as an ELF, using the BREW MP SDK instead of 4.0.2 SP19, compiling with
  `-fPIC` or VFP, or linking the full libc → rejection by `elf2mod` or a runtime trap.
- Getting the vtable slot order wrong silently reads garbage; confirm by arguments/arity and
  against firmware/headers.
- Suspending/resuming without recreating timers/objects; not initializing fields in
  `EVT_APP_START`; a coroutine calling BREW/GL on its own stack.
- 32 MiB heap with the module inside: structs and recomp caches eat tens of MiB and `malloc`
  fails silently; measure `sizeof` on the target and page the ROM through `IFile`.
- Copying code between incompatible licenses or committing ROM/firmware/SDK/OEM assets;
  `NOTICE.md` separates what is MIT from what is proprietary/open-source reference.
- Trusting an old save state to validate a rebuild, or a cold cache to compare determinism;
  both mask the change.
- An empty `GetNextButtonEvent` is `EFAILED` in HLE and `AEE_ENOMORE (47)` in the header; `GetConnectedDevices(0)`
  may return 0 in zeebx; zeebx's `QueryInterface` returns the same pointer for every IID.
- Thinking the Z-Wheel is the steering wheel: Z-Wheel (`tectoy.mod`, app 274755) is the OEM shell/store.
- Running concurrent/heavy builds on a full `/` or `/tmp` or on a machine without RAM; use the
  working disk and `CARGO_BUILD_JOBS=1`.
- Documenting "not measured" as fact; keep gaps explicit (physical Z-Pad, hardware,
  Windows/macOS backends, two controllers, rumble).

## Verification

- [ ] Own branch/worktree; clean `git status`; no ROM/firmware/SDK/secret/personal path.
- [ ] Build/test actually run and output checked (time, test names/count, filter), not just
      `exit 0`; HLE labeled as HLE and what is not measured listed.
- [ ] Proportional evidence: unit test, frame/hash/screenshot, WAV/energy, serial log, or
      measured memory/stack.
- [ ] Docs/AGENTS/PR body updated; API change with doc + test; `references/` and indexes
      consistent with what was discovered.
- [ ] `python3 scripts/okf_lint.py` returns `errors: 0`; if a concept was edited, updated
      `generated.at`, `sources`, footnotes, links, `index.md`/`references/index.md`, and `log.md`.
- [ ] The official OKF v0.3 validator also passed (in CI); `status`/`verified` changed only
      with real human review.

## References

Read on demand; each file is an OKF concept with sources, cross-links, and `status: draft`
until human review.

| File | Subject |
|---|---|
| `references/platform.md` | Hardware, BREW 4.0.2, ABI/vtables, memory, `.mod`/`.mif`/`.sig`/`.bar`, formats |
| `references/emulators.md` | HLE × LLE, Zeebx architecture, CPU, determinism, and save states |
| `references/toolchain-mod.md` | ARM/BREW, `elf2mod`/`cifc`, SDK/ZSDK, Ghidra, build module |
| `references/native-ports.md` | Native port/decomp, M0/M1, audio, memory, coroutines, CNK |
| `references/audio-video-assets.md` | Codecs/`IMedia`, MIDI, GLES/ATITC, video, asset optimization |
| `references/hid-controllers.md` | IHID, `hid_devices.cfg`, Dragon/Z-Pad/Boomerang, evdev/SDL |
| `references/reverse-engineering.md` | Ghidra, vtables, ROMFS/XIP, LLE, Z-Wheel, `zeebo-wiki` |
| `references/testing-provenance.md` | Evidence, tests, determinism, licenses, Git/PR |
| `references/coverage-and-start.md` | Coverage, gaps, and first day on Zeebx |

Index: [index.md](index.md) · maintenance: [AGENTS.md](AGENTS.md) · contributing:
[CONTRIBUTING.md](CONTRIBUTING.md) · license/provenance: [NOTICE.md](NOTICE.md) · history:
[log.md](log.md) · companion platform wiki:
[zeebo-wiki](https://github.com/requeijaum/zeebo-wiki).
