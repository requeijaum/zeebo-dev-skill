# Provenance and notices

This repository contains original text, commands and tools. It **does not redistribute**
the Zeebo/BREW SDK, firmware, ROMs, OEM binaries, or third-party game images or assets.

## Proprietary SDK and documentation

The platform references come largely from the **Zeebo / BREW 4.0.2 SDK** (headers, OEM API
Reference, Zeebo Developer Guide 0.97, Toolset with `elf2mod`/`cifc`) and from proprietary
technical material from Zeebo/Qualcomm/TecToy. They were used as a **study reference** for
API names, ABI, formats, limits and observed behavior. No file, header or substantial excerpt
of these materials is included in this repository.

“Zeebo”, “BREW”, “Qualcomm”, “TecToy” and related names belong to their respective owners;
the mention here is nominative/descriptive. This repository's documentation license
(CC-BY-4.0) and script license (MIT) **do not extend** to proprietary third-party material:
anyone who uses the SDK or reimplements the APIs must obtain the original materials under
their own terms. This is not legal advice; when in doubt, consult the terms of the SDK/tool.

## Open source projects studied

The facts and recipes were also distilled from open projects cited in `sources`, among them:

- **Zeebx / zeebx-core** — GPL-2.0-or-later;
- **Zeebulator** — GPLv3 (marcelotanisho's base);
- **Zeemu** — GPL-3.0;
- **curupira** — MIT;
- **ZSDK** — no license file in the studied checkout;
- **Infuse** — closed, used only as a black-box behavioral oracle.

No source code from these projects was copied into this repository; what is here is a summary
of behavior, API, format and our own measurements, with the origin recorded in the `sources`
fields. If any third-party code is incorporated in the future, it must keep the original
license and notices, and may only enter if that is compatible with the intended license and
use. Commands and flags here are technical recipes; check the terms of the tools you use.

## License of this repository

- **Documentation content** (`SKILL.md`, `README.md`, `AGENTS.md`, `NOTICE.md`,
  `CONTRIBUTING.md`, `CLAUDE.md`, `index.md`, `log.md`, `.github/ISSUE_TEMPLATE/`, and
  `references/`) is licensed under **CC-BY-4.0** — see
  [LICENSE-CC-BY-4.0.txt](LICENSE-CC-BY-4.0.txt).
- **Original scripts, tests, and automation** (`scripts/`, `tests/`, `.github/workflows/`)
  are licensed under **MIT** — see [LICENSE](LICENSE).

These licenses cover only this repository's original material. They grant no rights over the
SDK, firmware, trademarks, or third-party property, and do not imply endorsement by
Zeebo/TecToy/Qualcomm or by the authors of the cited open-source projects.

## Own measurements

Captures from physical devices, memory/audio/frame measurements and execution observations
were made locally and are cited as scope (`scope:`) when there is no public URL. They do not
include personal data, keys or proprietary dumps.
