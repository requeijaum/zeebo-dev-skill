---
type: Reference
title: Platform — hardware, BREW 4.0.2 and formats
description: "Zeebo hardware facts, BREW execution model, ABI, memory and file formats."
tags: [zeebo, brew, hardware, abi, formats]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:08:03Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97 (Zeebo Inc., 2009), §2.1 and ch. 3"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: ARCHITECTURE.md and docs/"
  - id: brew-sdk
    resource: "scope: BREW 4.0.2 SP19 headers and Qualcomm OEM API reference"
    title: "BREW 4.0.2 SP19 SDK"
---

# Platform: hardware, BREW 4.0.2 and formats

## 1. Hardware (source: Zeebo Developer Guide 0.97, dumps and public research)

Consolidated table from the Developer Guide[^zeebo-developer-guide], the SDK headers[^brew-sdk] and the Zeebx architecture[^zeebx-emu].

| Block | Fact |
|---|---|
| Chipset | **Qualcomm MSM7201A** + RTR6280 (RF) + PM7540 (PMIC) |
| Application CPU | **ARM11 / ARM1136** (ARMv6) at 528 MHz + **QDSP-5** |
| Modem CPU | ARM9 + QDSP-4 inside the MSM7201A |
| GPU | **Adreno 130** (Imageon Z430 lineage) + MDP (composition/scan-out) |
| RAM | 128 MB DDR SDRAM + 32 MB DDR stacked on the SoC |
| NAND | 1 GB shared (firmware, games, saves, cache) |
| Video | composite PAL-M/NTSC output; framebuffer **640×480, 4:3, RGB565** |
| Audio | MIDI/wavetable 72 voices, 512 KiB wavetable, 44 kHz; MP3, PCM, ADPCM (`0x0011`), CMX, QCELP |
| 3D | **OpenGL ES 1.0+ Common Profile** via BREW extension; fixed-point (`GLfixed`) is common |
| 2D | BREW 2D (`IDisplay`, `IGraphics`, `IBitmap`) |
| I/O | 3× USB 2.0 host (accessories), 1× USB OTG, SD, RCA, GSM/UMTS |
| OS | customized **BREW 4.0.2** (Zeebo/TecToy) |
| Input | 2 USB HID controllers via `IHID`/`IHIDDevice`/`ISignal` |

NAND boot: PBL → QCSBL → OEMSBL1/2 → APPSBL → APPS + AMSS. APPS is the BREW firmware
(`1.1.2_APPS.bin`); AMSS is the modem. For HLE, none of this runs at runtime — the dumps are
ground truth for disassembly and ABI checking.

The official guide also states: **32 MB heap** per app (the already-loaded module sits inside it),
**32 KB stack** (threads may request more), **game save up to 64 KB** in
`/mod/<game>/udata/` on NAND (the SD is only documented for game installation; writing to
`fs:/card0/udata` is unproven on the console). The guide recommends 35 displayed FPS to avoid
flicker on TV; measure logical Hz and displayed Hz separately.

## 2. BREW execution model

BREW is a COM-like C environment on top of the AEE:

- Every API is an interface with a **vtable**: `IShell`, `IDisplay`, `IGraphics`, `IBitmap`,
  `IFileMgr`, `IFile`, `ISound`, `ISoundPlayer`, `IMedia`, `IHID`, `IHIDDevice`, `ISignal`,
  `IHeap`, `IFont`, `IImage`, `IWeb`, `INetMgr`…
- The app is a relocatable DLL (`.mod`). The first symbol of `.text` is **`AEEMod_Load`**, which
  registers the module's `CreateInstance` when the AEE loads the module.
- Instances are created by `ISHELL_CreateInstance(shell, ClassID, &obj)`. The ClassID is a `u32`
  (e.g. Media Player `0x01010EF6`); the project's `.bid` declares its own ClassIDs.
- **Event-driven, no `main()`**: `HandleEvent(app, eCode, wParam, dwParam)` receives
  `EVT_APP_START`, `EVT_APP_STOP`, `EVT_APP_SUSPEND/RESUME`, `EVT_KEY`, `EVT_USER`…; continuous
  work is a timer (`ISHELL_SetTimer`) and `AEECallback`. The app returns control to the AEE every
  frame; in HLE this leaves the "frame loop" on the host.
- No libc with I/O or heap: allocation is the AEE's `MALLOC`/`FREE`/`REALLOC`; files go through
  `IFileMgr`/`IFile`; there is no `stdio`. C++ global constructors do not run automatically in the
  BREW model (and some vendor `AEEModGen.c` files don't call them either).
- The app core is cooperative/single-threaded; real multitasking is discouraged.
- The **Zeebo** adds `IHID`/`IHIDDevice` + `ISignal`, OpenGL ES 1.x via EGL over
  `IDisplay`/`IBitmap`, and fixed-point math in many games.

### AEE HELPERS

Besides the object vtables, dynamic modules use a function-pointer table supplied by the
loader (`MALLOC`, `STRLEN`, `memcpy`, `sprintf`…). The address of this table arrives in
two words before the loaded image and the `elf2mod` stub copies it into the module; for
this reason the module **cannot be loaded at address 0** and the helpers table needs the same
trampolines as the vtables. The firmware's `AEEHelperFuncs` (`0x10A7440C` in APPS 1.1.2) has 200
slots (re-checked against `zeebo-wiki`/`zeebo-lle`, 2026-12-22); pure string/memory helpers run
native code, runtime-coupled ones read TLS/AppContext.

### ABI, vtables and pitfalls

- **Slot order is ABI.** Use the BREW 4.0.2 SP19 headers as the canonical source and check
  against the firmware's real vtable (`IFILEMGR_VTBL_Z200.txt`/`vtbl.ods`) when in doubt.
- In HLE, the classic trick: vtables in an unmapped sentinel-address region; `BLX` to
  there raises `FETCH_UNMAPPED`, the address encodes `(interface, slot)`, the emulator reads `r0..r3`
  and the stack per AAPCS and returns `r0`.
- AAPCS: `this` in `r0`; 4 arguments include `r0` (`this`), so the real 4th parameter is in
  **`r3`**, not at `[sp]`. Check arity in the header before reading the stack.
- `QueryInterface` must return a valid object + `0` **or** `NULL` + `ECLASSNOTSUPPORT (3)`.
  Returning `0` with `*ppObj == NULL` crashes `widgets.mod` with a jump to a null vtable.
- In LLE, the measured rule for the title's `IShell`/`IDisplay` is `index = SDK line + 2`, but
  widget/forms/btfe callers index `IDisplay` as SDK + 1. Always log
  `(family, slot, LR)` and infer from the shape of the arguments; see `reverse-engineering.md`.

## 3. Anatomy of a title

Real example (Z-Wheel, OEM shell, App ID **274755**):

```
mif/274755.mif                  metadata + icons/boxart
mod/274755/
    tectoy.mod                  relocatable ARM binary
    tectoy.sig                  signature/authorization
    tectoy.mif                  referenced inside the .sig
    tectoy.bar / *.brf          resources (strings, bitmaps, i18n _pt/_es/_esmx)
    *.qxt / *.qxm / *.qxa       QXEngine assets (texture, model, animation)
    *.bmp *.png *.gif *.mp3 *.wav
    preload.xml, uiconfig.xml, tectoy.cfg, tt_prefs.db, rootca.cer
```

The module directory is named after the App ID. The game may have per-language `.bar`/`.brf` files and its own
SQLite databases (`tt_game_info`, `tt_prefs.db`).

### `.mod`

Not ELF. Output of Qualcomm's `elf2mod`: an ARM ELF with `.text` at base 0, `.data`/`.bss`
following, `AEEMod_Load` as the first symbol of `.text`, linked with `--emit-relocs`, and
turned into a self-relocating blob with an embedded relocation table. Observed in
`tectoy.mod`:

```
+0x00: 2 ARM branches
+0x08: "BREW" (magic)
+0x0c: format version
+0x10: code/entry offset (0x40 in a module, 0x200 in an external module with stub)
+0x18/0x1c: code+data size/offsets
+0x40: first ARM instruction -> AEEMod_Load
```

External module with `BREW` v1 stub (`tectoy.mod`): `+0x00..+0x1FF` is the relocation stub
(`magic` at +0, `code_off = 0x200` at +0x18); entering at `+0` copies words from
`[mod_base-8, mod_base-4]` to `[mod_base+0x1F8, mod_base+0x1FC]` and jumps to
`mod_base+0x200`. Ghidra addresses imported at `0x10000` map to runtime as
`mod_base + (VA_ghidra - 0x10000)`.

The official linker script (`elf2mod.x`) forces `*.o(.text.AEEMod_Load)` to the start; read it before
blaming the compiler for a wrong offset.

### `.mif`

Binary with a header and an offset table, followed by fixed-size records:

- applet: 20 B (`clsid, 0, app_id, 0, flags`);
- class dependency: 8 B (`clsid, 0`);
- privileges: 4 B (mask; `0x07AF` includes `PL_FILE`, omits `PL_SHARED_WRITE`).

`AEECLSID_CARD0_ACCESS = 0x0101414E` is what grants `fs:/card0/`. In full applets tested on
hardware, the `.mif` is usually a resource table (title, 64×64 and 16×16 icons, module,
applet, dependencies). `cifc` 7.10 (Toolset, under Wine) generates the `.mif`: the block that becomes
a dependency is **`Dependencies { ... }` at the top of the `.cif`**; `deps = { ... }` inside `Applet`
is silently ignored. Check the bytes with `cifc -input_mif x.mif -pre x.cif`.

The `.mif` must sit next to the `.mod` with the same basename and a ClassID consistent with the `.bid`;
`zeebx` discovers which applet to create from it.

### `.sig`, `.bar`/`.brf`, QXEngine, GGZ

- `.sig`: execution authorization/signature; contains the `.mif` name. HLE emulators usually
  skip the cryptographic check, but the file is part of the package in many titles.
- `.bar`/`.brf`: BREW resource files (strings, bitmaps, i18n); `.brf` appears per language.
- `.qxt/.qxm/.qxa`: assets of the **QXEngine** (Qualcomm's 3D engine shipped with the Zeebo
  SDK). It is ordinary ARM code linked into the app; it runs in the JIT if the BREW APIs below exist.
- `.ggz`/GGZ: compressed asset files used by several games; open unpackers exist
  (e.g. `TuxbrewTools`/`ggzbrewtools`, OpenZeebo's `ggzupk.py`). Do not trust a layout without
  checking it against the real file.

## 4. Console security (only matters for real hardware)

- Each console has a 14-character `61u.key` that enables dev mode via SD; it was generated by an
  internal tool and has not leaked. The known path is to extract it from the console (JTAG) or use an
  unlocked console.
- Digital code signing is the BREW MP mechanism; an HLE emulator ignores it.
- NAND dumps, modified bootloaders and keys do **not** go into this repo or any public git.

## 5. What counts as "fact" here

Specification facts come from the Developer Guide 0.97 and the SDK 4.0.2 SP19 headers; format
facts come from dumps and `elf2mod`; behavior facts come from measurement. Where the older
document contradicts the current code, the current code wins — and the skill should be corrected.

## Related

- [Emulators](emulators.md) — how these APIs and formats become HLE/LLE runtime.
- [Toolchain](toolchain-mod.md) — how the `.mod`/`.mif` formats are produced and reversed.
- [HID controllers](hid-controllers.md) — Zeebo's input extension over BREW.
- [Coverage and first day](coverage-and-start.md) — onboarding and gaps.
- [Reference index](index.md) — OKF catalog of this folder.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 (Zeebo Inc., 2009), §2.1 and ch. 3.
[^brew-sdk]: BREW 4.0.2 SP19 headers and OEM API Reference.
[^zeebx-emu]: Zeebx repository: ARCHITECTURE.md and docs/.
