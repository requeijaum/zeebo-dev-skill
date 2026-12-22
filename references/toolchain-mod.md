---
type: Reference
title: Toolchain — from C/C++ to .mod and from .mod back to C
description: "BREW SDKs, .mod build/packaging recipe, .mif, ZSDK, elf2mod/cifc and Ghidra."
tags: [zeebo, brew, toolchain, elf2mod, mif, zsdk, ghidra]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:02:31Z" }
sources:
  - id: brew-sdk-toolset
    resource: "scope: BREW 4.0.2 SP19 SDK headers and Toolset 7.10 elf2mod/cifc"
    title: "BREW 4.0.2 SP19 SDK and Toolset"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator and CLI behavior"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
---

# Toolchain: from C/C++ to `.mod`, from `.mod` back to C

The recipe comes from the SDK/Toolset[^brew-sdk-toolset]; the `zeebx` behavior and the wiki rules below come from the repository[^zeebx-emu] and the wiki[^zeebo-wiki].

## 1. What exists for building

The Zeebo uses **BREW 4.0.2** (service pack 19 is the reference used by the projects). Three
families of SDK/CRT show up in practice:

| Piece | Use |
|---|---|
| BREW 4.0.2 SP19 headers | Canonical source of vtables/classes; use them for applet code |
| `elf2mod.x` + `elf2mod.exe` (Toolset) | Linker script + `.mod` packager; `elf2mod.exe` runs under Wine |
| `cifc.exe` (Toolset 7.10) | Compiles `.cif` → `.mif` (and decompiles `.mif` → `.cif`) |
| `AEEModGen.c` / `AEEAppGen.c` | AEE contract (`AEEMod_Load`, `IModule`, `AEEApplet`) |
| `zsdk-src` | C++14 PAL over BREW, with its own CRT (`brew_crt`), scripts and headers; not the official SDK |
| `zsdk-src/third_party/brew_crt/AEEModGen.c` | Places `AEEMod_Load` in `.text.AEEMod_Load`, which `elf2mod.x` puts at offset 0 |
| MP SDK/BREW MP | **Avoid** in a Zeebo applet: it pulls in classes the HLE lacks (e.g. `MemCache1 0x0106e415`) and the module dies with `returned 1` |

Golden rules:

- Use the `BREW 4.0.2 SP19` headers; do not mix with BREW MP.
- `elf2mod` requires the **first symbol of `.text` = `AEEMod_Load`**; the chosen `AEEModGen.c`
  decides where the symbol lands.
- The `.mif` needs a ClassID equal to the `.bid`, the same basename as the `.mod`, and must sit next to it.
- `.bar`/resource files must be packed with the project's own tool; do not
  hand-craft a `.bar` without checking the format.

## 2. Building an applet from scratch (C, official SDK)

Recipe that `elf2mod` accepts (adjust paths to your checkout):

```bash
arm-none-eabi-gcc -c -Os -fno-builtin -ffreestanding -nostdinc -fno-common \
  -march=armv6 -mcpu=arm1136j-s -mapcs-frame -mno-thumb-interwork \
  -mfloat-abi=soft \
  -DDYNAMIC_APP -DBREW_STATIC_APP -DAEE_SIMULATOR=0 '-D__declspec(x)=' \
  app.c AEEModGen.c AEEAppGen.c

arm-none-eabi-ld --emit-relocs -T ../toolset/bin/elf2mod/src/gnu/elf2mod.x \
  -e AEEMod_Load app.o AEEModGen.o AEEAppGen.o -lgcc -o app.elf

WINEDEBUG=-all wine ../toolset/bin/elf2mod.exe -output app.mod app.elf
```

ELF checklist before packaging:

- `arm-none-eabi-nm app.elf | grep AEEMod_Load` and the offset in the `.mod` (`+0x40` or `+0x200`
  depending on the module type);
- `arm-none-eabi-objdump -d app.elf` — no VFP/coprocessor 10/11 instructions if you
  compiled soft-float;
- **no** `-fPIC` (GOT is rejected by `elf2mod`);
- no libc/newlib in the final link of a small applet: shims for `memcpy/memset/memcmp/strlen/strcmp`
  and `__errno` if `libm` needs it; gcc emits `memcpy` for struct copies;
- if using C++, compile with `-fno-exceptions -fno-rtti -fno-threadsafe-statics
  -fno-use-cxa-atexit` and provide `operator new/delete`, `__cxa_*` and whatever the runtime asks for.

### `.mif`: minimal format and resource table

- **Minimal** (60 bytes, applet only): `0x20`-byte header (magic `0x0011` at +0, table offset
  at +0x10, section count at +0x14), bounds table and records; 20 B applet
  `(clsid, 0, app_id(1000), 0, flags)`. Carries no privileges or dependencies.
- **With privileges/dependencies** (`.cif` → `cifc.exe`): use a **top-level**
  `Dependencies { 0x0101414E }` block for `AEECLSID_CARD0_ACCESS`; `deps = { ... }` inside
  `Applet` is ignored by `cifc` 7.10 (compile and decompile to check that the byte appears).
- **Resource table** used by hardware-tested homebrew (e.g. the Zeebo Backup project):
  title `(type 1, id 20)` UTF-16, icons `(6, 21)` 64×64 and `(6, 23)` 16×16, module
  `(0x5000, 0)` with 40 bytes `pack('<6I4H2I', 0x1002, 0,0,0,0,0, privileges, 0, 1, deps_count, 0,0)`
  and `privileges = 0xFFFF`, applet `(0x5000, 2)` 20 bytes `(clsid, 0, 20, 0, 0)`, dependency
  `(0x5000, 3)` = `0x0101414E` + trailing zero. Folder/mif/mod with the same 8.3-safe stem; an empty `.sig`
  works in homebrew tests, but it is not an official signature. This is a recipe
  **validated on hardware by third parties**; check your own case (not a universal guarantee).
- `zeebx` finds the ClassID from the sibling `.mif`; if the `.mif` is missing or the `.bid` differs, the error is
  immediate.

## 3. ZSDK (C++14 PAL) and non-Windows builds

ZSDK is a C++14 platform library (`-fno-exceptions -fno-rtti`, 32 MB budget),
with public headers free of BREW/GL types. Points that have already cost time:

1. Configure in a build directory **outside the repo** (scratch), with
   `-DBREW_SDK_ROOT=<scratch>/brew-sdk` and the `arm-none-eabi` toolchain.
2. The CMake post-build runs `tools/elf2mod/elf2mod.exe` directly and fails with
   `Permission denied` on Linux. The library and the `.elf` still link; run separately:
   `WINEDEBUG=-all WINEPREFIX=<scratch>/wp wine tools/elf2mod/elf2mod.exe -output X.mod X.elf`
   and likewise for `cifc.exe -mif X.mif X.cif`. Only treat the `FAILED` as real if it is not that
   packaging step.
3. Changed `tools/elf2mod/elf2mod.x`? Delete the `.elf` files before ninja: the link does not track the
   script.
4. Headers `AEEHIDButtons.h`/`AEEHIDThumbsticks.h` are not in every SDK; provisional shims
   compile, but **do not prove** button IDs. Ask for the real headers before claiming a mapping.
5. `AEERSA.h` includes `..\\..\\inc\\X.h` with literal backslashes; copy the headers with
   that literal name if needed.
6. C linked with newlib pulls in `.ARM.exidx`, which makes `elf2mod` fail with "Symbol not in
   PT_LOAD segment"; the linker script discards `.ARM.exidx` and C libs need
   `-fno-unwind-tables -fno-asynchronous-unwind-tables`.
7. **Constructor order**: `AEEModGen.c` from `third_party/brew_crt` runs `__init_array`
   at the top of `AEEMod_Load`, **before** `g_pvtAEEStdLibEntry` is set; a constructor that
   calls `MALLOC` jumps to PC 0. Setting `g_pvtAEEStdLibEntry = (AEEHelpers*)ph` before the loop
   fixes it.
8. `inc/` with symlinks breaks when the SDK is copied to another machine (headers resolve via
   `../../inc`): use `rsync -rL` for brew40/shadow40/inc/sdk40; do not copy the 500 MB MP SDK.
9. Linking with newlib/libstdc++: `--specs=<newlib>/nosys.specs`, `-L<newlib dir>`; define
   `__dso_handle` hidden, `_init`, `_fini` and `_open/_read/_lseek/_fstat/_write` over IFileMgr
   if using stdio.
10. `zeebx` maps the module directory as the app FS, but rejects symlinks; use a hard link
    for large files. A `zeebx` fault PC maps to ELF as `pc - 0x10200`; `pc`/`lr`
    may be a block start — confirm with call-count bisection
    (`-finstrument-functions` + ring buffer + stop counter) instead of trusting an address.

For the large C++ build (recomp), see also `native-ports.md` — `-ffp-contract=off`, the
`INT32` trick, libm and libstdc++ nano's `tree.o` are details that change the outcome.

## 4. ZSDK: Lua and API conventions

ZSDK facts that avoid rework (C++14, no exceptions/RTTI, 32 MB budget):

- **Embedded Lua** (`zsdk::script::LuaVM`, `third_party/lua` = Lua 5.4.7 MIT) is compiled with
  `LUA_32BITS`: integers are 32-bit and overflow silently — use small LCGs, not constants
  like `1103515245`. `print` must be routed to the Logger: newlib's stdout on the Zeebo falls into the
  CRT's abort stub and hangs the app. Sandbox has only `base/table/string/math/utf8/coroutine`;
  `dofile`/`loadfile` removed; `require` only reads `script:/` through the Vfs, validates names and caches in the
  registry.
- **Binding parity**: `python3 tools/check_bindings.py` requires that each subsystem in
  `include/zsdk/<x>` has a C ABI header, a bridge and a Lua binding, and that each declared C function
  is bound in Lua. When exposing a new API, add it in all three layers or explicitly exempt it
  in the tool and say so in the PR.
- **Conventions already decided**: `fs::Vfs` with prefixes `home: udata: script: sd:`, rejects `..`
  in mounted paths and passes an unmounted prefix through to native; asynchronous save without threads
  (`BeginSaveSlot` copies ≤4096 B, `PumpAsync` writes per frame budget, header/magic written
  last so an interrupted save fails validation); Logger with at most 4 sinks +
  size-limited `FileLogSink` (NAND wear); `graphics::Frame` RAII for clear/2D/
  SwapBuffers.
- **API pitfalls**: do not name a public method `GetFreeSpace` (it is a macro in `windows.h` and
  breaks the PC build; use `GetFreeBytes`). `IFILEMGR_Rename` fails if the destination exists: remove it
  first and keep the `.tmp` as a recovery copy. Every Zeebo app must handle gamepad detection and
  suspend/resume: `IAppDelegate` has `OnGamepadConnected/Disconnected`; Home (short
  press) is `AVK_CLR` and must map to the same logical button as the HID; the official helper marks
  Start and stick clicks as unavailable (Start arrives only as `AVK_SELECT`).
- **Engine study**: headers of libdragon/libogc/KallistiOS/ps2sdk/pspsdk are design inspiration;
  do not copy code (licenses). List what was read and what was not.

## 5. Reversing a `.mod`: headless Ghidra

- Tool: `analyzeHeadless` (Ghidra 12.1 + JDK 21 in current projects). On a low-RAM machine:
  `MAXMEM=2G` (recommended to run in a scope with memory/CPU limits, e.g.
  `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=1G -p CPUQuota=200% nice -n 10`);
  import+export of a 590 KB module costs ~4 min and ~800 MB.
- Raw import: `-loader BinaryLoader -loader-baseAddr 0x10000 -processor ARM:LE:32:v6`.
  **Base 0x10000** (entry `AEEMod_Load` at `0x10040`); confirm with two proofs: documented
  function entries land on real starts and a known instruction pattern appears at the
  expected address. Do **not** force a function at an unproven address.
- Export C with a Ghidra script (`DecompInterface.decompileFunction` in a loop to a `.c`).
  Re-analyze targets with `-process <name> -noanalysis -postScript`; full import only when
  necessary.
- **Mapping functions without symbols**: the binary has assert/log strings with original `.c`
  names (`Shop_Form.c`, `DLQueueDB.c`, etc.). Extract strings with address (base + offset),
  resolve `s_..._<addr>` labels in the decompiled C and group each function by the most-cited `.c`;
  ~38% direct coverage, propagate the rest through the call graph.
- The ARM/Thumb mix produces constructor warnings; ~99% of functions decompile.
- Runtime addresses: `VA_ghidra` imported at `0x10000` corresponds to
  `mod_base + (VA_ghidra - 0x10000)`; addresses cited in the zeebx documentation are memory
  addresses (not file offsets).
- For the **analysis engine** of a function, read `references/reverse-engineering.md`; to
  compile back, use the recipe above and test on a clean boot.

## 6. Where to test

- `zeebx run X.mod --seconds=3 --trace` lists unknown classes and is the first smoke test.
  It **does not go through `Session`**; session hooks/patches need `zeebx session`.
- `zeebx session pkg.zip --seconds=N --keys=ms:b1:900,... --shots=ms,... --dump=out.bmp
  --serial=log --no-end-of-life` when available; see current flags in the checkout's `--help`.
- `--keys` drives the **pad** (IHID), not `EVT_KEY`; for `EVT_KEY` use `--key-names` with the names
  from `Key::by_name` (`select`, `right`, `clr`, `confirma`). The pad's `start` arrives as
  `AVK_ZB_CONFIRM 0xe064`, not `AVK_SELECT`.
- `--dump-gl=DIR` / `--dump=f.bmp` / `--shots` record visual output; inspect with a vision
  agent and/or compare hashes. Long captures (hundreds of virtual seconds) go in the background
  and the files are read afterwards.
- The game log/DBGPRINTF and the serial are the source for counts (opened files, audio, SQL).
  Do not conclude state from a single frame; take two frames and check HUD/text.

## 7. Common errors and diagnosis

| Symptom | Likely cause |
|---|---|
| `no .mif next to the module says which applet to create` | `.mif` missing/not paired or ClassID mismatch |
| `returned 1` when loading an applet | BREW MP headers instead of 4.0.2 / stock `AEEModGen.c` / `AEEMod_Load` not at the start |
| `Symbol not in PT_LOAD segment` | `.ARM.exidx` not discarded, libstdc++/newlib pulling in an extra section |
| `Permission denied` in the ZSDK build | post-build called `elf2mod.exe` without Wine; run the packaging separately |
| Trap at low/zero PC after load | global constructor ran before `g_pvtAEEStdLibEntry` |
| Trap `pc` reported by zeebx doesn't match ELF | `pc - 0x10200`; `pc` may be a block start; bisect calls |
| Game opens but no input | keyboard doesn't feed IHID; use `--keys`/pad; check `GetConnectedDevices` |
| Old save masks a change | `.zbxstate` restored an old `mem.module`; test on a clean boot |

## 8. Provenance

The commands and flags above come from measured experience in open projects (Zeebx, ZSDK, SA1/SA2/RSDK/Daytona
ports, Z-Wheel). Do not copy the source code of those projects into another with an incompatible
license; adapt the procedure and keep the credit in your repo's notes. Where the recipe
depends on a specific SDK/tool version, record the version used in the build.

## Related

- [Platform](platform.md) — `.mod`/`.mif` format, ABI and memory.
- [Emulators](emulators.md) — how to test the result and configure Zeebx.
- [Native ports](native-ports.md) — what to prove before/after linking a game.
- [Reverse engineering](reverse-engineering.md) — reading the binary and vtables.
- [Reference index](index.md) — OKF catalog of this folder.

[^brew-sdk-toolset]: BREW 4.0.2 SP19 (headers) and Toolset 7.10 (elf2mod/cifc).
[^zeebx-emu]: ZeebxTeam/zeebx-emu — CLI, loader and module loader.
[^zeebo-wiki]: requeijaum/zeebo-wiki — platform facts.
