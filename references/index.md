# Referências

Conceitos OKF v0.3 deste bundle. Cada arquivo tem `type`, `description`, `tags`, `sources` e
links para os conceitos vizinhos.

# Fundamentos

* [Plataforma](platform.md) — Fatos de hardware, modelo de execução BREW, ABI, memória e formatos de arquivo do Zeebo.
* [Emuladores](emulators.md) — Comparação HLE × LLE, arquitetura do Zeebx, backends de CPU, determinismo e release.

# Construção e portabilidade

* [Toolchain](toolchain-mod.md) — SDKs BREW, receita de compilação/empacotamento `.mod`, `.mif`, ZSDK, elf2mod/cifc e Ghidra.
* [Ports nativos](native-ports.md) — Método de port de jogos/decomps para `.mod` ARM11: marcos M0/M1, áudio, memória, coroutines e gates.
* [Áudio, vídeo e assets](audio-video-assets.md) — Codecs e `IMedia`, MIDI, GLES/ATITC, vídeo FMV e otimização de assets para a NAND de 1 GB.

# Onboarding e manutenção

* [Cobertura e primeiro dia](coverage-and-start.md) — Mapa do que este bundle cobre, o que ainda falta e comandos iniciais para construir e testar o Zeebx.

# Entrada e investigação

* [Controles HID](hid-controllers.md) — IHID, `hid_devices.cfg`, VID/PID dos controles oficiais, Dragon/Z-Pad no Linux e Boomerang real.
* [Engenharia reversa](reverse-engineering.md) — ABI/vtables, ROMFS/XIP da firmware 1.1.2, LLE, Ghidra, comportamento de shell e regras do `zeebo-wiki`.

# Qualidade e método

* [Evidência e proveniência](testing-provenance.md) — Escada de evidência, determinismo, licenças/proveniência, ambiente de build e disciplina de Git/PR.
