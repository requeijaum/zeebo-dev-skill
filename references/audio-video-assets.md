---
type: Reference
title: Audio, video and assets
description: "Codecs and IMedia, MIDI/SoundFont/offload, GLES/ATITC, FMV video, and asset optimization for the 1 GB NAND."
tags: [zeebo, audio, video, gles, assets, optimization]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:08:03Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97, §9 and audio/video limits"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: audio/video implementation"
  - id: port-measurements
    resource: "scope: Zeebo ports audio/video/asset measurements (2026)"
    title: "Port measurements"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
---

# Audio, video and assets

Codec and audio limits come from the Developer Guide[^zeebo-developer-guide], the behavior implemented in Zeebx[^zeebx-emu], port measurements[^port-measurements] and the wiki notes[^zeebo-wiki].

## 1. Audio: what the hardware and the HLE actually play

### Console limits

- Zeebo output/mixer: **MIDI/wavetable** (72 voices, 512 KiB table, 44 kHz), **MP3**,
  **PCM**, **IMA ADPCM** (WAV tag `0x0011`), **CMX**, **QCELP**.
- The official guide (§9) allows **1 MIDI stream + up to 4 encoded `IMedia`** of the same type.
  Treat this as a voice/channel budget when designing music + SFX + voices.
- The `1.1.2_APPS.bin` firmware (QDSP-5) has native handlers for `audio/mp3`
  (`AEECLSID_MEDIAMP3`), `audio/wav` (`PCM`/`IMA ADPCM`), `audio/aac` (`AEECLSID_MEDIAAAC`) and
  `AEECLSID_MEDIAPCM` (via `ISource`). There is **no** native Ogg/Vorbis or Opus handler.
- `zeebx` (Symphonia) decodes CBR and VBR MP3 with an Xing/Info tag, Ogg/Vorbis and WAV
  PCM/IMA ADPCM; it does not enable AAC/QCP/MPEG-4. So a port that uses Vorbis/Opus will have to
  decode in software on the ARM11 and feed `MEDIAPCM` — this works on both targets, but costs
  CPU (on the order of 6–14% of an ARM11 for stereo BGM, ~3% for mono voice; measure your own case).

### `IMedia` API and pitfalls

- Usual classes: `AEECLSID_MEDIAPCM`, `AEECLSID_MEDIAADPCM`, `AEECLSID_MEDIAMIDI`,
  `AEECLSID_MEDIAMP3`, `AEECLSID_MEDIAAAC`.
- `IMEDIA_SetMediaData` with `AEEMediaData{ MMD_BUFFER | MMD_FILE_NAME, ... }`; for `MMD_BUFFER`
  keep the buffer alive until `Stop`/`Release`.
- **A successful `SetMediaData`/`Play` is not sound.** Capture WAV (`--dump-audio`) and compare with
  host decoding (energy, waveform, duration, loop); for game audio, check that the game's own
  sound table reaches the right request.
- Concurrency: capture each source alone and together with the same duration/input; align and compare
  the residual. Two successful `Play` calls or aggregate RMS do not prove that both contribute.
- `MM_STATUS_DONE` can arrive with `nCmd == MM_CMD_SETMEDIAPARM` (volume/pan change); it is **not
  end of music**. Filter on `nCmd == MM_CMD_PLAY`; increment a generation counter before Stop/
  preemption and ignore DONE/ABORT from a previous generation; release the clip through the applet
  path (timer/event), not inside the callback.
- `MMD_FILE_NAME` behaves differently across classes/paths; success can be silence.
  If file-based MP3 is silent in the HLE, try `AEECLSID_MEDIAMP3` with an `MMD_BUFFER` read via
  `IFile`.
- File inside a PAK: prove the whole chain `PAK/IFile → buffer → MMD_BUFFER → IMedia`;
  a probe with a loose file does not validate the PAK reader.

### MIDI, wavetable, SoundFont and synthesis offload

- The Zeebo's exact timbre comes from the firmware's 512 KiB wavetable; a substitute SoundFont
  (e.g. `rustysynth` in Zeebx) mitigates this, but may sound different from the console. Say
  "substitute" in the report, not "identical". Eleven arcade ports deliver their soundtrack as
  MIDI (`audio/mid` through `IMedia`); MIDI is a score, not samples[^zeebx-emu].
- Zeebx has two MIDI backends: the built-in wavetable (the default fallback, 22,050 Hz) and the
  sample-bank synthesizer using **`rustysynth`** (MIT, pure Rust, feature `soundfont`; enabled
  for the core and desktop builds, so the Libretro core stays free of host audio libraries).
  Both synthesize at 22,050 Hz and the mixer resamples; the log/report records which hypothesis
  is in use ("no MIDI sample bank" vs "MIDI sample bank at ...").
- Bank lookup and controls: `<device root>/soundfonts/*.sf2` or `ZEEBX_SOUNDFONT`; headless
  `[audio] soundfont = PATH` in `config.ini` or `--soundfont=PATH`; Libretro option
  `zeebx_soundfont`; Qt/egui Settings › Audio. Without a readable bank, MIDI falls back to the
  wavetable and says so — it does not fail silently.
- SF2 only: `rustysynth` rejects SF3 (MuseScore_General Lite, 32.6 MB MIT, is `.sf3` and is not
  read by this path). `rustysynth` 1.3.6 also has a `smpl` boundary hazard that Zeebx guards
  and tests. Do not copy Zeebulator's MIDI renderer even though its license is compatible;
  `rustysynth` is MIT, pure Rust, and works for every build[^zeebx-emu].
- **Long-synthesis offload (`midi::decode_nonblocking`)**: tracks up to 2 s synthesize on the
  caller's thread; longer tracks allocate a `LiveBuffer`, return the sound immediately, and a
  `zeebx-midi` thread (128 KiB stack) fills the buffer while the mixer waits for available
  samples. If the thread cannot start, it falls back to blocking synthesis. On Vita the worker
  lowers its priority because a long track on the game thread costs about a third of a frame.
  `MAX_SECONDS = 300` caps broken scores; `long_synthesis_does_not_block_the_caller` is the gate.
- Offload pitfalls: the FIFO queue, Stop cancellation, virtual DONE, and a consumer reading a
  buffer before synthesis writes it can cut or delay the end; `Sound::synthesizing` / the
  "sample not written yet" guard prevents reading uninitialized audio. Validate with a WAV
  capture, not by ear, and do not assume the thread finished.
- The audio refactor contract for the host path: one `AudioHost` owns the output, canonical rate
  and log; the boundary counts produced/accepted frames and device rate; BREW's
  `ISoundPlayer_Play` contract is one active sound per object and a new `Play` refused until
  `Stop`; sound end follows the virtual clock, not the mixer. The #43 regression tests should
  pin these behaviours[^zeebx-emu].
- When generating/editing music in a port: preserve loop markers (intro + loop body separate) so as
  not to duplicate ~45% of the body in MP3; re-encode carefully (very low bitrates produce
  hiss on cymbals; 128–160 kbps CBR or VBR ~144k are usually the sweet spot).

### Minimal audio proof

1. A separate M0 probe with known PCM, IMA ADPCM and MIDI, via the official SDK.
2. Capture with `--dump-audio`; write WAV on the host.
3. Compare duration/energy/waveform with a reference decoder (ffmpeg/sox);
   for loops, compare segments crossing the expected period.
4. Only then plug in the game's mixer/engine; validate the game's real call (table →
   `IMedia`) and not just the probe.

## 2. Video and GLES

- **640×480 RGB565** framebuffer; PAL-M/NTSC composite output; 2D via `IDisplay`/`IGraphics`/
  `IBitmap`; 3D via **OpenGL ES 1.0+** with BREW extensions (EGL over `IDisplay`/`IBitmap`).
- Many games use **`GLfixed`**. An implementation that only converts to float can
  produce skewed geometry from rounding; respect fixed-point semantics.
- Relevant extensions: **ATITC** (compressed texture), matrix palette, point sprites,
  `glDrawTexOES`/`GL_OES_draw_texture`.
- **ATITC**: header flags `1` = RGB → `GL_COMPRESSED_RGB_ATI_TC` (`0x8C92`), `2` = RGBA →
  `0x8C93`; reject tiled files; validate `dataOffset` and size before decoding.
- **Upload alignment**: the default `GL_UNPACK_ALIGNMENT` of 4 corrupts/shifts `Alpha8`/`RGB888`
  if the pitch is not a multiple; use 1 for those cases. Drain `glGetError` before checking for an
  error; don't treat an advertised extension as proof of performance.
- `glDrawTexOES` is one call per sprite; a `SpriteBatch2D` that merges N quads into one draw call
  may be faster on the CPU, but only switch with measurement on the hardware (the submission cost on
  the Adreno 130/MDP is not the same as on the host).
- In Zeebx, the GLES 1.1 software rasterizer reproduces the pipeline on the host; on the real console the
  GPU is the Adreno 130. GPU/`gl*` performance in the emulator does **not** predict the hardware.
- **FMV video** in ports (e.g. SA1): MPEG-1 Program Stream without audio (`ffmpeg -f mpeg
  -c:v mpeg1video -an`) keeping the expected `.sfd` name; demux `0xE0` packets directly and audio
  separately (`mp3` on QDSP-5). `pl_mpeg` on the ARM11 is expensive: 320×240 ≈ 28.5 ms/frame,
  256×192 ≈ 14 ms/frame in one measured port — measure yours before fixing a resolution.

## 3. Assets and distribution on the card/NAND

- Console NAND = **1 GB shared** (firmware + games + saves + cache). A large port
  must fit with margin; typical profiles (measured on SA1) range from "high fidelity ≤620 MiB"
  to "eNAND lite ≤230 MiB" depending on the target; define an explicit budget and margin.
- No Dreamcast CD-R tricks (dummy sectors, GD-ROM TOC, `adxenc`) in the Zeebo package:
  there is no ADX/GD-ROM hardware and a dummy sector wastes flash.
- Package build chain: separate staging → transformations → emulator verification →
  installation. **Never** overwrite the source in place without an explicit output path; back up and
  compare hashes before/after.
- Asset replacements (audio, video, textures) need a **corresponding stub/hook**:
  don't delete `.adx`/`.afs`/`.mlt`/`.prs`/SH-4 programs without recording the hook that returns the
  virtual file (`zgdfs`/`zADXF_LoadPartition`/overlay) and without validating that the game asks for
  it. Removing an unreferenced file is different from removing a file whose open fails and the
  game restarts.
- Zeebo port textures: ATITC/PALETTE4-8/16bpp formats depending on the engine; if there is
  texture translation (e.g. PVR/DC → ATITC/palette), validate visually in specific scenes,
  not just total bytes.
- Size optimization is **non-destructive** by default: profile/config, staging, re-encoding of
  BGM/voice/SFX/video, wave deduplication, removal of unreferenced leftovers. Every saving
  comes with a budget, a generated file/hash and a verification gate.
- Verify with numbers: total and per-folder size, in-game heap peak, level load time,
  frame rate; and capture a segment of the real game (not just the menu) after the change.
- `zeebx` reads files by module directory but rejects symlinks; for large files use a
  hard link or a real path. To install/run with cards, the VFS maps `fs:/card0`/drives
  according to project options; test on the target frontend.

## 4. Asset formats and compression

- `.qxt/.qxm/.qxa` (QXEngine): texture/model/animation; QXEngine is an ARM lib that runs on the
  JIT as long as the BREW APIs exist.
- `.bar/.brf`: BREW resources; strings/bitmaps/i18n per language.
- `.ggz`: compressed assets used in titles; there are open unpackers (e.g. `ggzbrewtools`,
  `ggzupk.py`). Check the real format before trusting an offset table.
- Proprietary audio/video formats of ports (`.zva`, `.zsf`, `.ztx`, PVR, `.sfd`)
  are **specific to each port/game**. Study the target game's table and loader; don't import
  the neighboring port's format just because it's Sonic.

## 5. Evidence checklist for audio/video/assets

- [ ] WAV captured and compared on the host (waveform/energy/duration/loop), not just the
      API return.
- [ ] At least two frames of the real game (not just the menu) and a correlated log.
- [ ] If an asset was swapped: source file preserved, explicit staging, hash before/after,
      project gate green.
- [ ] If claiming performance: ms/frame, FPS or load time measured on the target of the
      claim (zeebx ≠ console; CPU ≠ GPU).
- [ ] Explicit gaps: codec untested on hardware, QDSP vs software, Adreno GPU vs
      rasterizer, final package size and NAND margin.

## Related

- [Platform](platform.md) — audio, GPU, memory and NAND limits.
- [Native ports](native-ports.md) — how audio probes enter the port.
- [Evidence and provenance](testing-provenance.md) — how to prove sound/video and label HLE.
- [Reference index](index.md) — OKF catalog of this folder.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97, §9 (audio) and video/GLES sections.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — audio/video and GLES implementation.
[^port-measurements]: Port audio, video and asset measurements (2026).
[^zeebo-wiki]: requeijaum/zeebo-wiki — platform and GLES notes.
