# Change log

## 2026-12-22

* **Update**: translated the bundle body to English; dual-licensed documentation as
  **CC-BY-4.0** (`LICENSE-CC-BY-4.0.txt`) and scripts/tests/automation as **MIT** (`LICENSE`);
  added the `zeebo-wiki` companion reference; expanded Libretro/release and
  MIDI/SoundFont/synthesis-offload coverage; re-checked sensitive firmware facts against
  `zeebo-wiki`/`zeebo-lle` and corrected `AEEHelperFuncs` to **200 slots** (191 nonzero in
  `1.1.2_APPS.bin`) and the XIP note to **26 `.mod` entries / 20 unique paths** (seven
  system-extension modules), after a direct read of the firmware directory; prepared `v0.1.0`.
* **Update**: `SKILL.md` trimmed to ~193 lines / 12 KB (router + rules + quick reference),
  with detail moved to the concepts; added `references/coverage-and-start.md`; `[^id]`
  footnotes in the 9 concepts; `status: draft` on all until human review; `CONTRIBUTING.md`
  and issue template; stronger profile lint (actors, URLs, human `verified`, unit tests);
  CI now also runs the official OKF v0.3 validator pinned by commit.
* **Audit**: added `NOTICE.md` stating that the proprietary Zeebo/BREW SDK/documentation are a
  study reference (no redistribution) and separating the repository's licenses from the cited
  open-source projects. (Later in the same day the documentation moved to CC-BY-4.0; scripts
  remain MIT.)
* **Audit**: review against the official OKF v0.3 validator, the Hermes skill standard and
  the primary sources; fixed invalid actors in `sources[].author`, the
  `hermes-agent/deepseek-flash` authorship, index descriptions matching those of the
  concepts, and added the missing ZSDK/Lua and SH-4 hand-port (CNK) sections.
* **Update**: Converted the repository to OKF v0.3 (`type`/`sources`/`generated`
  frontmatter, cross-links between concepts, `index.md` at the root and in `references/`,
  `log.md`, `AGENTS.md`, `CLAUDE.md` and the `scripts/okf_lint.py` validator).
* **Update**: `SKILL.md` aligned with the Hermes Agent skill standard (description ≤60
  characters, `version`/`author`/`platforms`/`metadata.hermes`, sections `When to Use`,
  `Prerequisites`, `How to Run`, `Quick Reference`, `Procedure`, `Pitfalls`, `Verification`).

## 2026-12-21

* **Creation**: Created the `zeebo-dev` skill with `SKILL.md`, `README.md`, `LICENSE` and
  eight references in `references/`, condensing experience in HLE/LLE emulation, the BREW
  toolchain, native ports, audio/video/assets, HID, RE and evidence discipline.
