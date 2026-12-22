---
type: Playbook
title: Evidence, testing, licenses and workflow
description: "Evidence ladder, determinism, licenses/provenance, build environment and Git/PR discipline."
tags: [zeebo, testing, evidence, licenses, provenance, workflow]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:02:31Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: build, tests and docs/AGENTS.md"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
  - id: project-measurements
    resource: "scope: project measurement logs and incident notes (2026)"
    title: "Project measurements"
---

# Evidence, testing, licenses and workflow

The evidence ladder combines the guide[^zeebo-developer-guide], Zeebx rules/docs[^zeebx-emu], wiki notes[^zeebo-wiki] and project measurements[^project-measurements].

## 1. The house rule: every claim comes with a measurement

In this domain it is easy to write a plausible sentence and see it become "fact" in the next handoff. The
standard is: every relevant claim points to an instrument, a file, a log or a hash.
Without that, explicitly write **not measured / hypothesis**.

Evidence ladder (from weakest to strongest for each kind of claim):

| Claim | Weak evidence | Good evidence |
|---|---|---|
| Builds/packages | `exit 0` | binary produced, ELF without VFP, `.mod` with `AEEMod_Load` at the expected offset, ClassID in the `.mif` matches |
| Loads/runs | "it opened" | `EVT_APP_START` log, counts, no trap; clean second boot |
| Renders | single screenshot | two frames at different moments, expected HUD/text, hash/contact sheet, correlated log |
| Input | "it responded" | correct named button in the log + visible effect; for pad, IHID/HLE separate from keyboard |
| Audio | `Play` returned 0 | WAV captured, duration/energy/waveform compared with a host reference; loop verified |
| Memory | sum on paper | `sizeof` on the target ABI + peak/heap log + run under real load |
| Performance | "feels faster" | wall time + number of frames/instructions + same output (hash) before/after |
| Hardware | "works on zeebx" | test on the physical console, with build and package version; declare HLE if it did not go through hardware |

Derived rules:

- **HLE ≠ hardware.** A result in zeebx is "in zeebx" until proven on a console; heap/QDSP/GPU/IHID/NAND
  limitations are not exercised by the HLE in the same way.
- **An unexercised path has not been verified.** Equal hashes between builds can mean that
  the scene did not execute the code; force the condition (debug/title, checkpoint) and confirm in the log.
- **Beware of the instrument**: API call time in the emulator may include only the body and not
  the JIT halt/re-entry cost; time in `gl*` measures CPU submission/wait, not GPU;
  `GL_RENDERER` and an advertised extension prove neither the SoC nor performance.
- **Don't extrapolate headroom**: 32 MiB of heap with the module inside is the documented limit; if one game
  measured a different headroom, don't conclude another title has the same. Heap of other emulators (e.g.
  64 MB) is not the Zeebo's.
- **A log is not proof of order/state**: identical lines may be collapsed `(Nx)`; add a sequence
  number when order matters; counters in powers of 2 so as not to blow the quota.
- **A rejected hypothesis is also a result**: record what was tested and discarded (e.g. the
  `.zeebx-pacote` manifest does not explain the determinism; don't invent a cause without an instrument).

## 2. Determinism and cache

- The Zeebx frame is bit-for-bit reproducible **with the same extraction cache state**.
  Same ROM with a warm cache = same instruction count; a freshly extracted cache can shift
  `CreateInstance` and heap (measured: 760,815 vs 760,921 instructions, 64 bytes of heap). Warm the
  cache before comparing.
- Compare checkpoints below the headless plateau; above it the idle guest naturally varies.
- A `.zbxstate` save state stores the whole `mem.module`; validating new code with an old state is
  testing the old code. Always boot clean.
- When comparing builds, pin: binary, build flags, audio on/off (e.g. the same
  `check.sh` may end up with audio OFF if `AUDIO=1` is not in the environment), title/debug and
  cache warm-up.

## 3. Kinds of tests worth having

- **Host unit tests** for pure logic (parser, page cache, decoder, offset table);
  fast, catches logic regressions.
- **M0/M1 in the emulator** (see `native-ports.md`): minimal applet, file probe, audio
  probe; separates packaging/platform from the game.
- **Deterministic diff/replay**: capture frame/state on two builds, compare hash/bytes;
  `--dump-gl`, `--shots`, `--dump`, audio dumps and logs. Contact sheet with PIL + vision to
  assess visually; check average brightness first to find black/flicker.
- **Count/quota test**: check how many files were opened, how many unknown classes
  appeared, whether all `.ovl` linked, whether there are undefined/duplicates; gates
  must really fail (induce a failure and watch the gate fall).
- **Artifact integrity check**: `sha256sum`, `readelf`/`objdump`/`nm`, sizes,
  file counts, hash before/after installing a package.
- **Hardware test** for whatever claims hardware: build version in the log, reproducible
  procedure, list what was not tested.

## 4. Build environment and resources

- A development machine may have `/` and `/tmp` nearly full (tmpfs) and little RAM. Heavy builds
  and dumps go on a designated work disk, never on `/`/`/tmp`.
- For heavy Rust builds use `CARGO_BUILD_JOBS=1`; check `free -m` first; avoid two large builds
  in parallel; don't kill a process with `SIGKILL` — prefer `TERM`/`CONT` and wait.
  Session background processes may die on gateway restart; for durable work use a
  host service/manager.
- Beware of a `CARGO_TARGET_DIR` shared across worktrees (see `emulators.md`): it may
  run the other checkout's binary and mislead you.
- Build/deploy on another host: record the path/artifact and pull logs; don't assume a
  subagent that said "sent successfully" really delivered — verify the file/URL/ID.
- Destructive operations (deleting a build, replacing an installed package, killing a user process)
  need explicit authorization; keep a copy/hash of whatever you will touch.

## 5. Licenses and provenance

| Project | License | Practical rule |
|---|---|---|
| **Zeebx / zeebx-core** | GPL-2.0-or-later | May be read to understand behavior; PRs follow the repo's rules (GPL-2.0-or-later, no GPL-2.0-only) |
| **Zeebulator** (fork/base) | GPLv3 (marcelotanisho's base) | GPLv3 code; be careful when mixing with GPLv2-only |
| **Zeemu** | GPL-3.0 | Same |
| **curupira** | MIT | Study, **never copy** into a GPL/other project |
| **ZSDK** | no license file | Read the structure of `zeebo_input.cpp` etc.; don't copy without authorization |
| **Infuse** | closed | Black-box oracle only; do not redistribute |
| **Games/ROMs/firmware/OEM assets** | proprietary | Do not commit, do not publish; clean-room |

Rules:

- Technical facts and formats can be reimplemented from observation/API; **code**
  is not copied across incompatible licenses.
- Third-party text/config (control tables, cfgs, lists) is also licensed; don't assume
  "it's data, it's free". Keep `SOURCES.md`/provenance notes and don't redistribute raw files
  without checking the terms.
- In a GPL repo, check that a new dependency is compatible and that THIRD-PARTY-NOTICES tracks
  the lock; in an emulator PR, don't include GPL-2.0-only code if the resulting binary is GPLv3.
- No keys, tokens, passwords, personal data, internal IPs or machine paths in a public
  repo. Before pushing, scan the diff (strings/secrets). If a secret leaked, don't try to
  "fix" it by rewriting history without the owner's approval.

## 6. Git, commits and PRs

- Work on your own branch/worktree; don't alter another task's main checkout.
  `git worktree remove` before `add` when moving between filesystems.
- Check `git status --short`, `git diff --stat`, `git diff --check` before committing. Don't
  commit builds, dumps, logs, saves, `.env` or large artifacts.
- Commit message in Zeebx: **a declarative sentence in Portuguese**, no conventional prefix in the
  recent history; the body explains why, not repeating the diff. In other repos, follow the
  local style.
- PR: body with Summary, Verification (commands and **real** test counts, separating new from
  re-run) and "Not measured / follow-ups". Review the body against the current diff/base before
  requesting review; don't copy sentences from an old PR without checking.
- `gh pr edit --body-file` can fail silently in repositories with classic Projects;
  use the REST API (`gh api --method PATCH repos/O/R/pulls/N -F body=@arquivo`) and confirm the
  size/field re-read.
- CI only via `workflow_dispatch` is not a failure; say "no checks" instead of inventing. If a
  workflow only runs on the tag (Android APK, ARM core), warn that it still needs to be triggered before the tag.
- In review: honest status (what passed, what failed pre-existing, what was not
  measured). Don't pile on open PRs without review; wait or ask before stacking another one.
- PR audit: compare `commits`, `files`, `mergeable/mergeStateStatus`, `reviews` and
  comments against the real git state; a MERGEABLE/CLEAN PR is no substitute for human review.

## 7. Safety and posture

- A question beats a guess: if it can't be known (e.g. whether a controller reports a hat as
  key or axis, whether a license allows redistributing a cfg), say which instrument/source
  would resolve it instead of choosing the most likely path.
- Prefer the option of greatest ambition/scope when the user asks for the maximum, but keep
  incrementalism only where it reduces real risk; don't offer "conservative" by reflex.
- Work in parallel when tasks are independent (e.g. subagents for research),
  but treat subagent results as self-reports: check the artifact/file/URL before
  saying it exists.
- Don't interrupt the user's work without authorization; when pausing a build/process, verify that no
  orphaned `cargo`/`rustc`/`cc1` remain if the request was to stop.
- What wasn't measured stays marked as not measured — including in this skill. Update it
  when you learn something new.

## Related

- [Platform](platform.md) — hardware and platform limits that become test criteria.
- [Emulators](emulators.md) — determinism, cache and save state in Zeebx.
- [Native ports](native-ports.md) — M0/M1, audio and port gates.
- [Audio, video and assets](audio-video-assets.md) — how to prove sound/video and optimize assets.
- [Reference index](index.md) — OKF catalog of this folder.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — build, tests, docs/AGENTS.md.
[^zeebo-wiki]: requeijaum/zeebo-wiki.
[^project-measurements]: Measurement logs and incident notes from the projects (2026).
