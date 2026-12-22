---
type: Reference
title: Emulators — HLE, LLE and the ecosystem
description: "HLE vs LLE comparison, Zeebx architecture, CPU backends, determinism and release."
tags: [zeebo, emulation, hle, lle, zeebx, architecture]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:08:03Z" }
sources:
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: ARCHITECTURE.md and docs/implementation"
  - id: zeebx-core
    resource: https://github.com/ZeebxTeam/zeebx-core
    title: "Zeebx core library"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki and firmware notes"
  - id: project-measurements
    resource: "scope: HLE/LLE project measurements and regression harness logs (2026)"
    title: "Project measurements"
---

# Emulators: HLE, LLE and the ecosystem

Zeebx architecture and commands come from the official repository and docs[^zeebx-emu] and from the core[^zeebx-core]; the comparison with the firmware and the harness use wiki notes[^zeebo-wiki] and project measurements[^project-measurements].

## 1. Two paths, two purposes

| | HLE (reimplement BREW) | LLE (boot the firmware) |
|---|---|---|
| What runs | the game's ARM binary on an emulated core; BREW APIs are served by the host | real firmware (`1.1.2_APPS.bin` + `1.1.2_AMSS.bin`) on ARM11 + ARM926 |
| Needs NAND/AMSS | no | yes (legal/distribution issue) |
| Emulates SoC/GPU/DSP/modem | no | yes (or much more of it) |
| Effort until "something runs" | months | years |
| Accuracy | depends on API fidelity | high, limited by what the hardware model covers |
| Practical use | playing and testing titles | ground truth for ABI/behavior, wiki, bring-up |

Zeebx's strategy is HLE. The dumped firmware serves as a **disassembly reference** to learn
what an API does when the header is ambiguous, not as a runtime dependency.

HLE has two philosophical traps:

1. **Wide API coverage is not playability.** An emulator with 50 interfaces implemented may run fewer
   games than another with 13 well-built modules. Measure "game X reaches the menu / draws a frame /
   responds to input / plays audio", not the number of classes.
2. **HLE is not hardware.** Success in the emulator does not prove the 32 MiB heap, the Adreno 130 GPU, QDSP-5
   or a physical IHID. Anyone publishing results should label them "in zeebx" or "on the console".

## 2. HLE emulator ecosystem (overview)

| Emu | Author/origin | Language/base | Notes |
|---|---|---|---|
| **Zeebx** | ZeebxTeam | Rust, Dynarmic (A32) and an interpreter for wasm32 | Public reference emulator; 2026 sweep: 45–48 of ~62 titles run and draw; GLES 1.1 software rasterizer; Qt, egui/CLI, headless, libretro, Android, iOS, Switch frontends |
| **Zeebulator** | the group's working fork (based on marcelotanisho's) | C++ | Research base; two CPU backends (interpreter and Dynarmic); regression testkit with frozen frames |
| **Zeemu** | mrpostiga | C++ ~44k | Many interfaces on paper; playability unproven; GPL-3.0 |
| **Infuse** | Tuxality | closed C++, Dynarmic | Binary only; some games playable; useful as a black-box **behavior oracle** |
| **curupira** | independent | sibling HLE (MIT) | Study its behavior; **never copy code** into GPL-2.0 projects |

Beyond these, `zeebo-lle` is the firmware LLE project. The ecosystem overlaps: macros, tables
and facts circulate, but licenses do not. Keep track of each fact's origin and do not copy implementation
across incompatible licenses.

## 3. Zeebx architecture (what to know before opening the code)

- `ARCHITECTURE.md` is the official overview; `docs/implementation/` has one doc per subsystem.
- **Trampoline**: vtables at unmapped sentinel addresses; `FETCH_UNMAPPED` decodes
  `(interface, slot)` via `brew/aee.rs`; `Machine::dispatch` runs the native implementation and
  returns `r0`; the return uses a sentinel `lr`. There is no ARM stub or jump table in the guest.
- **CPU**: `CpuBackend` trait (`cpu/mod.rs`). Native uses **Dynarmic** (A32, ARMv6K); wasm32 uses an
  interpreter (Dynarmic does not compile to WebAssembly). Unicorn was removed.
- **Layers**: `frontends/*` → `Session` → `Machine` → `CpuBackend`; `Machine` knows nothing about
  windows; `Session` is a running game (speed, measurement, frontends). `Session::step`
  returns control to the UI on each slice; Dynarmic is pinned to the thread where it was created (JIT on the same
  thread as the UI).
- **Modules**: `loader/` (`.mod`, `.mif`, `.bar`, `.zip`), `brew/` (AEE, slots, helpers, heap,
  objects, cformat, fmath, crypto, sql, vfs), `video/` (GLES 1.1 rasterizer, GS, ATC,
  paltex, display, font, icon, gif), `audio/` (mixer, WAV, MP3, MIDI), `input/`, `session`,
  `ui/` (library, settings, saves, acervo, i18n — some `ui/` modules are used by the
  **core**, not just the window), `machine/*` (one file per BREW interface).
- **GLES**: software rasterizer for OpenGL ES 1.1, including fixed-point; keeping
  bit-exact reproduction is a deliberate decision. A real GPU backend costs that guarantee.
- **Features**: `desktop` (eframe/gilrs/minifb/Discord…), `audio` (cpal; Android via Oboe),
  `gl` (no host), `gpu` (glutin; implies `gl`), `soundfont` (MIDI via rustysynth). **The Libretro
  core does not link host libraries**; `libretro.yml` enforces this with `ldd`. Before adding
  `#[cfg(feature = "desktop")]`, ask whether it is really desktop-only: wrong gates have already broken
  Android, which is only assembled on the tag.
- **Determinism**: the frame is reproducible bit for bit **given the same extraction cache
  state**. The same ROM with a warm cache gives the same instruction count; with a freshly
  extracted cache it may give one extra `CreateInstance` and a heap shifted by 64 bytes. Warm the cache before
  comparing. The `.zeebx-pacote` manifest hypothesis was tested and rejected; do not invent a
  cause without measuring.
- **Save state** `.zbxstate`: serializes all of `mem.module` and requires the same `module.len()`;
  restoring an old state overwrites the code of the freshly compiled `.mod`. Validate a rebuild on a
  clean boot.
- **CLI `run`/`bench` vs `Session`**: `run`/`bench` parse the module directly in `Machine` without
  going through `Session`; `Session` hooks (patch, options) do not apply to those commands. To smoke
  test a hook use `zeebx session <pkg> --seconds=N` and also test the disabled path.
- **Practical build/test**:
  - a dedicated worktree from `upstream/development`;
  - `CARGO_BUILD_JOBS=1` on a low-RAM machine; `free -m` first;
  - do not share `CARGO_TARGET_DIR` between worktrees without `touch src/lib.rs` and checking the
    timing/test names (Cargo may say `Finished` and run a binary from another worktree);
  - `cargo test --release --locked -p zeebx --lib`; Qt needs Qt 6.4+ (`qmake6`);
  - `zeebx-core` is a sibling repo; for a local patch, match the version and run `cargo update -p
    zeebx-core`, and remove the `[patch.crates-io]` before the PR;
  - headless: `ZEEBX_GPU=0`, `--dump-gl`, `--shots`, `--keys=ms:key[:duration]`, `--serial`,
    `--dump-audio`, `--no-end-of-life` as per the repo.

## 4. LLE: firmware architecture (`1.1.2_APPS.bin`)

The `zeebo-lle` project runs the real firmware on Unicorn ARM/Thumb. Facts that save days:

- **ROMFS/XIP**: `ConstFile` has 178 pointers at `0x11424B9C..0x11424E64`; each 24-byte
  descriptor is `{path_va, 0, payload_size, prefix_size, total_size, data_va}`. Several BREW
  modules are already **embedded** in the firmware as XIP, not missing from NAND: the directory
  has 26 `.mod` entries (20 unique `.mod` paths, all with `prefix_size = 8`), and the seven
  system-extension modules are `forms.mod`, `widgets.mod`, `isql.mod` (native SQLite3),
  `qcsans_ttf.mod`, `icontrols.mod`, `imenu.mod`, `framewidget.mod`; `tectoy.ttf` and
  `aeecontrols.bar` are in the same table. Before writing a shim, check whether it is already
  there. (Read directly from `1.1.2_APPS.bin` on 2026-12-22.)
- **XIP/BREW v1 prefix**: an XIP module has `prefix_size = 8` with `[data_va] = 0x00010000` and
  `[data_va+4] = 0x10A7440C`, ARM entry `AEEMod_Load` at `code_va = data_va+8` (enters
  Thumb via `add ip, pc, #1; bx ip`). An external `BREW` v1 module has a `0x200`-byte stub.
- **Memory map**: do not map an external module below `0x14EA0000` with the APPS PT_LOADs;
  `seg12` BSS covers `0x1140C000..0x14903000`; use `0x16000000+` to avoid `UC_ERR_MAP`.
- **Helper table** at `0x10A7440C` (**200 slots**; checked against `zeebo-wiki`/`zeebo-lle`,
  2026-12-22): string/memory helpers run
  natively; `MALLOC`/`FREE`/`DBGPRINTF`/`GETUPTIMEMS`/`GETAPPINSTANCE`/`GET_ACTIVE_ISHELL`
  depend on TLS (`[0xFF000FF0] -> +4 -> +8 = pIEnv`) or AppContext.
- **Core CLSIDs (BREWv4)** at `0x113DB660`/`0x10C3A018`/`0x10C38584`: `0x01001001` DISPLAY,
  `0x01001002` HEAP, `0x01001003` FILEMGR (do not swap! `isql.mod` calls IHeap with IFileMgr
  offsets if you swap), `0x01001011` IConfig, `0x01006C05` ZEEBOMCP, `0x01011810` ICM,
  `0x01012786..88` system fonts, `0x0100104F` IVectorModel.
- **`CreateInstance` order**: first the own core (`DISPLAY`, `HEAP`, `FILEMGR` +
  OEM constructors), then each ROM module in order, and only then a stub for whatever no module
  implemented. Delegating before stubbing makes the real OEM constructor run (e.g. `IConfig`,
  `ZEEBOMCP`). Each module's probe must be **free of side effects**:
  `*ppObj = 0` beforehand, a scratch pointer per call depth (a module writes `0` to what it receives when it does not
  implement the class). `rc == 0 && obj == NULL` is a failure; an OEM constructor may be time-dependent
  and need a retry — test the state (`icm-created`), not just the log.
- **Classes absent from the ROM**: `0x0102FA3E` is not exported by any of the seven
  system-extension XIP modules; a stub is only legitimate after the delegation loop returned
  `ECLASSNOTSUPPORT`.
- **Class registry** `0x10C3A018..`: 16-byte records `{clsid, flags, 0, ctor}`
  (ICM `0x10CA68D1`, ZEEBOMCP `0x11085CB9`, system control `0x01006C02` → `0x10E9F93F`).
- **Current limits**: `--boot-appmgr` still does not reach AppMgr; `--applet=<mod>` is routed to
  a specific runner (it is not a generic `.mod` validator); `--efs2-ls` scans ~69k dirents but
  payload extraction is quarantined. Do not promise what has not been gated.
- **Tests/gates**: every LLE change must come with a reproducible gate; if you use `zeebo-wiki`,
  consult and update the wiki at the end (dedicated section in `reverse-engineering.md`).

## 5. Regression harness and oracle

- Capture deterministic headless frames via canvas/NDJSON or `--dump-gl`/`--dump`; a SHA-256 hash
  of the PPM framebuffer is cheap and tells regression apart from visual variation.
- Compare **checkpoints below the headless plateau**; beyond it the idle guest is
  non-deterministic (varies).
- An external oracle (closed binary/reference emulator) can generate behavioral truth;
  treat it as a black box, do not copy code.
- For audio, capture WAV and compare energy/correlation/waveform; for input, assume that a
  synthetic keyboard proves HLE, not a physical IHID; for performance, measure with your own
  instrumentation (wall time + instruction count + buffers/frames), not with "feels
  faster".

## 6. Commit, version, release and Libretro (Zeebx)

- The official integration branch is `upstream/development` (`ZeebxTeam/zeebx-emu`), not `dev`.
- `Cargo.lock` is versioned; CI uses `--locked`; a new workspace member enters the lock in the same
  commit. If a dependency changed, run `ferramentas/avisos_de_terceiros.py` and commit
  `THIRD-PARTY-NOTICES.txt`.
- The CLI binary name is `zeebx`; zeebx commit messages are a declarative sentence in
  Portuguese, with no conventional prefix in the recent history.

### Libretro core

- Build it isolated with `cargo build --release --locked -p zeebx-libretro`; the core must not
  link desktop or host libraries (no window/audio controller backend). `libretro.yml` enforces
  this with `ldd`; a new `dep:` in the wrong feature breaks the core build.
- The core takes `.mod`, `.zip` and `.7z`, supplies video/audio/input to the frontend, and keeps
  content, saves and device data in separate roots (the frontend's save directory under
  `zeebx/`); network access from the guest is off by default.
- A Libretro frame must be deterministic: no `Instant`/wall-clock braking; audio frames per
  `retro_run` follow **virtual** elapsed time; the desktop `Session::step()` is not the frame
  driver. Software RGB565 640×480 (4:3) was the MVP; save state (versioned), `.7z` and hardware
  rendering are implemented in the current plan. `docs/libretro/LIBRETRO_PLAN.md` records the
  state measured on 2026-09-22: Linux AArch64 is the distribution target for R36S/R35S/RGB20S and
  RG40XX-H (muOS Pixie or newer), requesting GLES 3 for hardware and falling back to software.
- **The `.so`/`.dylib`/`.a` core and `zeebx_libretro.info` are a pair.** A stale `.info` next to
  a new core makes RetroArch's scan mark everything `??`; the `.info` capability fields must
  match what the ABI does. `ferramentas/verifica_core.py` opens the library with `dlopen` and
  calls the ABI (it is not `nm`): it catches a dependency missing at link time.
- Installation helpers: `ferramentas/instala_core.py` copies the core **and** the `.info`
  together (RetroArch and muOS layouts; on muOS the `.info` lives under
  `share/emulator/retroarch/info/` with assignments under `share/info/assign/`), optionally
  installing the MIDI bank; `ferramentas/instala_arkos.py` handles ArkOS; `ferramentas/testa_zeebx.sh`
  is the on-device test harness. Playlist/DAT/cover generation lives in `ferramentas/`.
- In muOS the AArch64 core goes to `opt/muos/share/core`; the MIDI bank is optional. Release
  packages also publish `zeebx_libretro-switch.zip` for the Switch static core; that `.a`
  does not link alone (the `switch_jit_*`/`switch_spinlock_*` symbols come from ROMBundler).

### Release, packaging and updates

- The release workflow builds installers/packages from `cargo-packager` metadata in each
  frontend's `Cargo.toml`; Qt installers do not deploy Qt through `cargo-packager` — the
  `release.yml` workflow is the full recipe, and Qt steps live in the shared `qt.yml`.
- Automatic update is offered on the AppImage, the Windows installer and the macOS `.app`;
  settings can disable startup checks and choose whether pre-releases count.
- **The public key in `src/ui/atualizacao.rs` and the `ZEEBX_ATUALIZADOR_CHAVE` release secret
  are a pair.** Changing one without the other makes every automatic update be rejected, and
  old installed versions can only leave by downloading manually.
- `THIRD-PARTY-NOTICES.txt` tracks `Cargo.lock`; after any dependency change run
  `python3 ferramentas/avisos_de_terceiros.py` and commit it. The release checks it.
- CI automatic trigger is the release tag (draft); `ci.yml`, `libretro.yml`, `headless.yml`,
  `android.yml`, `ios.yml` and `qt.yml` are `workflow_dispatch`. The Qt release steps live in a
  single shared workflow; `.so` + `.info` and the core ABI must stay in sync.
- User-facing release notes live under `docs/patch-notes/`.

## Related

- [Platform](platform.md) — BREW 4.0.2, ABI and formats the emulator implements.
- [Toolchain](toolchain-mod.md) — building/testing `.mod` and RE tools.
- [Evidence and provenance](testing-provenance.md) — how to measure and record what was verified.
- [Reference index](index.md) — OKF catalog of this folder.

[^zeebx-emu]: ZeebxTeam/zeebx-emu — ARCHITECTURE.md, docs/implementation, features and frontends.
[^zeebx-core]: ZeebxTeam/zeebx-core — core library.
[^zeebo-wiki]: requeijaum/zeebo-wiki — firmware and platform notes.
[^project-measurements]: Regression measurements and logs from the HLE/LLE projects (2026).
