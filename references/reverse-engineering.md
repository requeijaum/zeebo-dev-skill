---
type: Reference
title: Reverse Engineering, ABI and Firmware
description: "ABI/vtables, firmware 1.1.2 ROMFS/XIP, LLE, Ghidra, shell behavior, and zeebo-wiki rules."
tags: [zeebo, firmware, lle, reverse-engineering, abi, wiki]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:08:03Z" }
sources:
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki and firmware notes"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator source and docs"
  - id: firmware-notes
    resource: "scope: Zeebo firmware 1.1.2_APPS.bin dumps and zeebo-lle harness notes"
    title: "Firmware and LLE notes"
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97 and BREW 4.0.2 SP19 headers"
    title: "Zeebo Developer Guide 0.97"
---

# Reverse Engineering, ABI and Firmware

The addresses and rules below come from the firmware/LLE notes[^firmware-notes], the wiki[^zeebo-wiki], the Zeebx code/docs[^zeebx-emu] and the Developer Guide/SDK[^zeebo-developer-guide].

## 1. Starting point: what is already public

Before disassembling anything, gather the cheap sources:

- **BREW 4.0.2 SP19 headers** (`sdk/inc/AEE*.h`): SDK signatures and slot order.
- **Zeebo Developer Guide 0.97** and **BREW OEM API Reference**: documented behavior,
  memory limits, IHID, GLES, events, audio.
- **Dumps of firmware `1.1.2_APPS.bin`**: strings, ROMFS, real vtables, constructors.
- **Wiki (`zeebo-wiki`)**: platform facts, some already verified by execution; read it first
  to avoid redoing work, and update it at the end.
- **Open-source code of the ecosystem**: Zeebx, Zeebulator, Zeemu, curupira, ZSDK, ports. Read it to
  understand the API and behavior; respect licenses (see `testing-provenance.md`).

## 2. Vtables and ABI: the measured laws

- **Slot order is ABI.** A wrong offset raises no error: it reads the wrong argument and
  carries on. Use the headers as a reference, but confirm the index against firmware/execution.
- **Law measured in LLE:** for the title's own calls, `vtable index = SDK row + 2` in
  `IShell` and `IDisplay`. Examples: `IShell` `CreateInstance`=2, `GetDeviceInfo`=4,
  `SetTimer`=11, `CancelTimer`=12, `SendEvent`=21; `IDisplay` `DrawText`=5, `DrawRect`=6,
  `BitBlt`=7, `Update`=8, `GetDeviceBitmap`=17, `SetClipRect`=19, `GetClipRect`=20, `Clone`=21.
- **Measured exception:** widget/forms/btfe callers index their `IDisplay` as
  `SDK row + 1` (`DrawText`=4 when `r1 < 0x10000000`; otherwise it is btfe's `GetDestination`;
  `SetColor`=10 with `r1=1` for text and `RGBVAL` color `0xRRGGBBAA`; `DrawRect`=5 with
  `r2=RGB_NONE`; `Update`=7; `SetClipRect`=18; `GetClipRect`=19; `GetDeviceBitmap`=16).
  The "+2" was only validated on the title's calls; the first real widget repaint only appeared
  after shifting slots 5..19 by one. **Always log `(family, slot, LR)` and infer from the
  argument shape** (rect + color `0xFFFFFFFF` = DrawRect; one call per repaint =
  Update; `r1=NULL` and then `r1=&rc` = Set/GetClip). Update all gates when you change a
  trampoline.
- `CreateInstance`:
  - write `*ppObj = 0` before probing (AEE semantics); a stale pointer surviving a failed
    creation makes the caller drive the wrong object;
  - pass a **scratch pointer per call depth**, not the caller's: a module
    writes `0` into what it receives for a class it does not implement, and a module can call
    `CreateInstance` recursively;
  - `rc == 0 && obj == NULL` is a **failure**. An OEM constructor can return 0 without writing anything on
    early boot and work later; retrying once or twice is legitimate, and the gate must check the created
    object (e.g. `icm-created`), not just log;
  - order: core → ROM modules in order → stub only for what no module implemented.
- `QueryInterface` (slot 2 on `IQI`-derived interfaces such as `IFont`/`IBitmap`): return a valid
  object + 0, or `NULL` + `ECLASSNOTSUPPORT (3)`. `0` + `NULL` causes a jump to a null vtable
  in `widgets.mod`.
- **AAPCS**: `this` is `r0`; 4-argument methods use `r3` for the 4th, not `[sp]`.
- **`rc` and side effects**: `IFILEMGR_Rename` fails if the destination exists (remove it first; keep a
  `.tmp` for recovery); `SQL Exec` returns success even for rejected SQL (it only logs
  `SQL rejected: ...`) — a success return is never proof of effect.

## 3. Firmware `1.1.2_APPS.bin` and LLE

### ROMFS/XIP: do not mock what is already in ROM

- **ConstFile/ROMFS**: 178 pointers at `0x11424B9C..0x11424E64`; 24-byte descriptor
  `{path_va, 0, payload_size, prefix_size, total_size, data_va}`.
- Embedded XIP modules (not "missing classes"): `forms.mod` (`0x10425ED4`, export
  `0x01028E51`), `widgets.mod` (`0x11339580`, exports `0x01028E35`, `0x01028E2A`,
  `0x01028E14` + 50 widget classes), `isql.mod` (`0x10FAD3C8`, native SQLite3 at
  `0x0102C4E8`), `qcsans_ttf.mod` (`0x10BEE0E8`, `0x01035156`), `icontrols.mod`
  (`0x109D08C0`), `imenu.mod` (`0x109D560C`), `framewidget.mod` (`0x106143DC`), font
  `fs:/shared/fonts/tectoy.ttf` (`0x113A6BC0`), `aeecontrols.bar` (`0x104B3AA8`). They run
  in place in ARM/Thumb on Unicorn; they are not reimplemented in the HLE.
- **XIP module prefix**: `prefix_size = 8`, `[data_va] = 0x00010000`,
  `[data_va+4] = 0x10A7440C`, `AEEMod_Load` entry at `code_va = data_va + 8` (transition
  `add ip, pc, #1; bx ip` to Thumb).
- **External `BREW` v1 module**: `0x200`-byte stub at `+0x00..+0x1FF` (`magic = "BREW"`,
  `code_off = 0x200` at `+0x18`); `+0` copies `[mod_base-8, mod_base-4]` to
  `[mod_base+0x1F8, mod_base+0x1FC]` and jumps to `mod_base+0x200`. PC-relative `[rX, #-4]`
  helpers inside `tectoy.mod` read `code_base - 4`.
- **Mapping**: with the APPS PT_LOADs present, `seg12` BSS covers
  `0x1140C000..0x14903000` and `seg13` `0x14903000..0x14953040`; do not map an external module
  below `0x14EA0000`; use `0x16000000+` to avoid `UC_ERR_MAP`.

### Helpers, classes and registration

- `AEEHelperFuncs` at `0x10A7440C`: **200 slots** (re-checked against `zeebo-wiki`/`zeebo-lle`,
  2026-12-22). `memmove` +0x00, `memset` +0x04,
  `strcpy` +0x08, `strlen` +0x14, adjacent wstr* run natively. Those coupled to the runtime read
  TLS L4e UTCB `[0xFF000FF0] -> +4 -> +8 = pIEnv` (`IEnv` slot 4 = `ErrMalloc`, slot 5 =
  context query) or AppContext: `MALLOC` +0x68 (`0x10D6F945`, bit 31 = `ALLOC_NO_ZMEM`),
  `FREE` +0x6C (`0x11155879`), `REALLOC` +0x74 (`0x10D6F989`), `DBGPRINTF` +0x9C
  (`0x11155861`), `GETUPTIMEMS` +0xB0 (`0x1130A3ED`), `GETAPPINSTANCE` +0xC0 (`0x10989593`),
  `GET_ACTIVE_ISHELL` +0x1D0 (`0x10B9C635`, required by `isql.mod` init).
- **Core CLSIDs (BREWv4)** at `0x113DB660`/`0x10C3A018`/`0x10C38584`: `0x01001001` DISPLAY,
  `0x01001002` HEAP, `0x01001003` FILEMGR (vtable `0x113E0438`; **do not swap 1002/1003**),
  `0x01001011` IConfig (ctor `0x112F2AA9`; without it the title ignores `tectoy.cfg`/`uiconfig.xml`),
  `0x01006C05` ZEEBOMCP (`0x11085CB9`, ctor `0x11085CB9`), `0x01011810` ICM
  (`0x10CA68D1`), fonts `0x01012786..88` (`0x10AEC795`), `0x0100104F` IVectorModel
  (`0x105C6560`).
- **Class registration** at `0x10C3A018..`: 16-byte records `{clsid, flags, 0, ctor}`;
  system control `0x01006C02` → `0x10E9F93F`.
- `0x0102FA3E` (SQLite mutex signal factory) is not exported by any of the seven
  system-extension XIP modules (the 178-entry ConstFile directory has 26 `.mod` entries covering
  20 unique paths); stub it only after the delegation loop returns `ECLASSNOTSUPPORT`.

### Current LLE limits (do not promise beyond them)

- `--boot-appmgr` does not reach AppMgr (runs 5 s headless and stays in the boot loop; gate open at
  PC=0x14).
- `--applet=<mod>` is routed to a specific runner for a test applet; it is not a generic
  `.mod`/MIF validator.
- `--efs2-ls` scans 69,634 EFS2APPS dirents, but payload extraction remains quarantined outside
  proven blocks.
- Before implementing SD/EFS/AppMgr infrastructure, read `notes/EFS_APPMGR_ZWHEEL.md`,
  `notes/SDCC_FIRMWARE_MAP.md`, `tools/cpp/zeebo_sdcard.h`, `zeebo_brew_mif.h`: the project
  already carries a lot of this.

## 4. Applets and shell behavior (e.g. Z-Wheel/Tectoy)

Facts verified in BREW shell sessions (they apply to other applets that mimic the shell):

- The applet is event-driven; **if there is no armed timer or pending work, the session ends**
  ("the Z-Wheel exited at 0 ms"). An events-only menu needs a periodic timer (e.g. 33 ms)
  that redraws; in headless, a shell that stops drawing at rest does not receive keys and runs
  up to the ~110 s cap. Make "quiet" mode opt-in and prove input in the window/console first.
- Catalog/DB: `ISHELL_CreateInstance(0x0102c4e8)` = ISQLMgr; `Open(name, &db, flags)` creates an
  empty file if it does not exist — test with `IFILEMGR_Test("fs:/mod/<id>/<file>")` before opening a
  database you did not package. Database name `tt_game_info` has no `.db`; others have `.db`. Preferences
  table `PREFSINFO` columns `name, strValue, dwValue, flags`.
- `TITLETEXT.lang_id` pt = decimal `538997872` (`0x20207470`); an old hex value on the wiki
  was wrong.
- Zeebo keys: LEFT/RIGHT/UP/DOWN = `0xe033/34/31/32`, SELECT `0xe035`, confirm (b1)
  `0xe064`, back (b2) = `AVK_CLR 0xe030`. The pad's HOME button has its own UID.
- Boxart: `assets/games/<game_id>/boxart.bmp` 160×227, opened by
  `ISHELL_LoadImage("fs:/mod/274755/<boxart_path>/boxart.bmp")`, drawn by `IImage_Draw`.
- `ISHELL_StartApplet(clsid)` shows up in the log as `launch: 0x... -> <rom.zip>`.
- Shell audio: `ISHELL_CreateInstance(AEECLSID_MEDIAUTIL)` + `IMEDIAUTIL_CreateMedia` with
  `AEEMediaData{MMD_FILE_NAME, path}` decodes WAV/MP3 from the package; keep a fixed pool of
  effects and validate with a capture.
- Before any test that removes/replaces a profile file (catalog, prefs), save a
  copy with `sha256sum`, restore it, and compare the hash.
- Packaging applet/shell: do not run scripts that `rm -rf` the build if there is evidence
  to preserve; create the package in scratch by copying the ZIP and replacing only the module entry.
  Never publish a package containing OEM assets.

## 5. Z-Wheel is not the steering wheel

The **Z-Wheel** (`tectoy.mod`, App ID 274755, ~577 KB) is the **OEM shell/store**: carousel, Setup,
Shop, SQLite, `tectoy.ttf`, covers. It is not the steering-wheel accessory. On the physical console, under AppMgr,
the free BREW heap measures ~31,895 KB (~31.15 MiB); when launching a game via `ISHELL_StartApplet`, the
Z-Wheel stays loaded but handles `EVT_APP_SUSPEND` (`0x00082538` in `tectoymain.c`)
by destroying widgets/covers/font/catalog/audio/timers, costing ~630–700 KB (~30.4–30.5 MiB
free for the game). The official Zeebx source (`zeebx-emu`, branches `main`/`dev`) is a better
reference than reverse engineering old headers.

## 6. Ghidra and binary reading

- Setup and flags are in `toolchain-mod.md`. For functions without symbols, use log strings with
  a `.c` name to map ~38% directly and propagate through the graph.
- **Do not create a function at an unproven address**: it produces garbage decompilation in the middle of a function.
- Zeebx doc addresses are memory addresses; Ghidra base `0x10000` converts to
  runtime with `mod_base + (VA - 0x10000)`.
- For a crash without symbols in `zeebx`: the reported `pc` corresponds to ELF `pc - 0x10200` (on some
  targets); `pc`/`lr` may be a block start — use bisection via `-finstrument-functions` +
  ring buffer + stop counter instead of trusting one address.
- For LLE/Unicorn, validate instruction interpretation and the memory map with an execution
  gate (address/PC/created object), not just with the decompilation.

## 7. `zeebo-wiki`: publishing facts without holes

When updating the public wiki (pages in `z33b0tek/pages/*.md`):

- **Language**: English (a Portuguese draft was sent back for rewriting).
- **Content**: describe the **platform**, not a specific emulator; do not cite the name of an
  implementation in the public text.
- **Style**: one sentence per line; prose under 180 characters; every H2 with ≥3
  lines and ≥60 words; `Evidence:` closing each prose section with file/offset; external facts
  (named stacks, SDR) marked as third-party work.
- **Reflow caveats**: `reflow.py` treats `.` and `;` as sentence end (each clause on its
  own line; tables are exempt); it also breaks a period followed by a capital letter inside a code
  span — close the span before the period or quote it in two spans. Run until `0 line(s)`.
- **Gates**: `python3 tools/reflow.py --check pages/<page>.md`, `python3 tools/audit.py pages`,
  `python3 gen.py` (expects `lint clean`).
- **A new page only appears if it is in `GROUPS`** in `gen.py` (sidebar/index); add it to the
  right group, generate, and check `grep 'href="<page>.html"' site/index.html`.
- **Publishing is CI**: a push to `main` triggers `.github/workflows/pages.yml`; confirm with
  `gh run list --limit 2`, `gh run view <id> --json conclusion`, and `curl` of the published page
  (200 + link). `site/` is a gitignored build; never commit it.
- `pages/14-open-questions.md` is the register of unknowns/ideas: questions in a
  `Question | Evidence that would close it` table, ideas in `Opening | Grounding | First step`;
  `## Method` goes last, new sections before it.
- Check heading names before referencing "section X" (inventing a section name passes
  the gates and only shows up in the audit).

## 8. Evidence discipline in RE

- Every `[CONF]` claim has a file + offset/address or a reproducible log; a hypothesis does not
  become fact by repetition.
- A stub that "works" in the emulator may be masking real ROM code; before keeping a
  stub, prove that delegation returned `ECLASSNOTSUPPORT` or that the module is not in the dump.
- A run with `rc == 0` and a NULL object/empty telemetry is a failure; gate on state and log.
- Reverse engineering an OEM binary is for understanding format/behavior; do not copy code
  into a clean-room project nor distribute the binary. Keep sources and licenses recorded.

## Related

- [Platform](platform.md) — BREW, ABI/vtables and reversible formats.
- [Emulators](emulators.md) — HLE vs LLE and model limits.
- [Toolchain](toolchain-mod.md) — Ghidra, `elf2mod`, `.mod`/`.mif`.
- [Evidence and provenance](testing-provenance.md) — licenses, sources and rigor of claims.
- [Reference index](index.md) — OKF catalog of this folder.

[^firmware-notes]: LLE notes and harness on firmware 1.1.2 (APPS/AMSS).
[^zeebo-wiki]: requeijaum/zeebo-wiki — platform and firmware wiki.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — emulator source and docs.
[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 and BREW 4.0.2 SP19 headers.
