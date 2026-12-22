# Referências

Conceitos OKF v0.3 deste bundle. Cada arquivo tem `type`, `description`, `tags`, `sources` e
links para os conceitos vizinhos.

# Fundamentos

* [Plataforma](platform.md) — fatos de hardware, modelo de execução BREW, ABI, memória e formatos de arquivo do Zeebo.
* [Emuladores](emulators.md) — comparação HLE × LLE, arquitetura do Zeebx, backends de CPU, determinismo e release.

# Construção e portabilidade

* [Toolchain](toolchain-mod.md) — SDKs BREW, receita de compilação/empacotamento `.mod`, `.mif`, ZSDK, elf2mod/cifc e Ghidra.
* [Ports nativos](native-ports.md) — método de port de jogos/decomps para `.mod` ARM11: marcos M0/M1, áudio, memória, coroutines e gates.
* [Áudio, vídeo e assets](audio-video-assets.md) — codecs e `IMedia`, MIDI, GLES/ATITC, vídeo FMV e otimização de assets para a NAND de 1 GB.

# Entrada e investigação

* [Controles HID](hid-controllers.md) — IHID, `hid_devices.cfg`, VID/PID dos controles oficiais, Dragon/Z-Pad no Linux e Boomerang real.
* [Engenharia reversa](reverse-engineering.md) — ABI/vtables, ROMFS/XIP da firmware 1.1.2, LLE, Ghidra, comportamento de shell e regras do `zeebo-wiki`.

# Qualidade e método

* [Evidência e proveniência](testing-provenance.md) — escada de evidência, determinismo, licenças/proveniência, ambiente de build e disciplina de Git/PR.
