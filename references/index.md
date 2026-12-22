# References

OKF v0.3 concepts of this bundle. Each file has `type`, `description`, `tags`, `sources` and
links to neighboring concepts.

# Fundamentals

* [Platform](platform.md) — Zeebo hardware facts, BREW execution model, ABI, memory and file formats.
* [Emulators](emulators.md) — HLE vs LLE comparison, Zeebx architecture, CPU backends, determinism and release.

# Building and porting

* [Toolchain](toolchain-mod.md) — BREW SDKs, `.mod` build/packaging recipe, `.mif`, ZSDK, elf2mod/cifc and Ghidra.
* [Native ports](native-ports.md) — Method for porting games/decomps to an ARM11 `.mod`: milestones M0/M1, audio, memory, coroutines and gates.
* [Audio, video and assets](audio-video-assets.md) — Codecs and `IMedia`, MIDI/SoundFont/offload, GLES/ATITC, FMV video and asset optimization for the 1 GB NAND.

# Onboarding and maintenance

* [Coverage and first day](coverage-and-start.md) — Map of what this bundle covers, what is still missing, and starter commands to build and test Zeebx.

# Input and investigation

* [HID controllers](hid-controllers.md) — IHID, `hid_devices.cfg`, official controller VID/PIDs, Dragon/Z-Pad on Linux, and the real Boomerang.
* [Reverse engineering](reverse-engineering.md) — ABI/vtables, firmware 1.1.2 ROMFS/XIP, LLE, Ghidra, shell behavior, and `zeebo-wiki` rules.

# Quality and method

* [Evidence and provenance](testing-provenance.md) — Evidence ladder, determinism, licenses/provenance, build environment and Git/PR discipline.
