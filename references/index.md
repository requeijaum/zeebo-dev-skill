# References

OKF v0.3 concepts of this bundle. Each file has `type`, `description`, `tags`, `sources` and
links to neighboring concepts.

# Fundamentals

* [Platform](platform.md) — Zeebo hardware facts, BREW execution model, ABI, memory and file formats.
* [Emulators](emulators.md) — HLE × LLE comparison, Zeebx architecture, CPU backends, determinism and release.

# Building and porting

* [Toolchain](toolchain-mod.md) — BREW SDKs, `.mod`/`.mif` build/packaging recipe, ZSDK, elf2mod/cifc and Ghidra.
* [Native ports](native-ports.md) — Method for porting games/decomps to ARM11 `.mod`: M0/M1 milestones, audio, memory, coroutines and gates.
* [Audio, video and assets](audio-video-assets.md) — Codecs and `IMedia`, MIDI/SoundFont/offload, GLES/ATITC, FMV video and asset optimization for the 1 GB NAND.

# Onboarding and maintenance

* [Coverage and first day](coverage-and-start.md) — Map of what this bundle covers, what is still missing, and initial commands to build and test Zeebx.

# Input and investigation

* [HID controllers](hid-controllers.md) — IHID, `hid_devices.cfg`, VID/PID of the official controllers, Dragon/Z-Pad on Linux and real Boomerang.
* [Reverse engineering](reverse-engineering.md) — ABI/vtables, ROMFS/XIP of firmware 1.1.2, LLE, Ghidra, shell behavior and `zeebo-wiki` rules.

# Quality and method

* [Evidence and provenance](testing-provenance.md) — Evidence ladder, determinism, licenses/provenance, build environment and Git/PR discipline.
