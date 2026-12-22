---
type: Reference
title: Cobertura, lacunas e primeiro dia
description: "Mapa do que este bundle cobre, o que ainda falta e comandos iniciais para construir e testar o Zeebx."
tags: [zeebo, coverage, onboarding, quickstart, gaps]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: AGENTS.md, ARCHITECTURE.md and docs"
  - id: zeebx-core
    resource: https://github.com/ZeebxTeam/zeebx-core
    title: "Zeebx core library"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
  - id: project-measurements
    resource: "scope: project build/test commands and measurements (2026)"
    title: "Project build/test notes"
---

# Cobertura, lacunas e primeiro dia

Este conceito diz o que a skill cobre hoje, o que ela **não** cobre e como um colega novo
começa a trabalhar no Zeebx sem redescobrir os comandos básicos. Os comandos de build são
exemplos do checkout atual do Zeebx[^zeebx-emu]; confirme-os no `AGENTS.md` do seu checkout.

## Cobertura atual

| Assunto | Conceito principal | Observação |
|---|---|---|
| Hardware, BREW 4.0.2, ABI, memória, formatos | [Plataforma](platform.md) | guia, dumps, SDK e docs do Zeebx |
| HLE × LLE, arquitetura do Zeebx, CPU, determinismo | [Emuladores](emulators.md) | inclui save state e cache |
| SDK/toolchain, `.mod`/`.mif`, ZSDK, Ghidra | [Toolchain](toolchain-mod.md) | receitas de compilação e RE |
| Port nativo/decomp, M0/M1, coroutines, CNK | [Ports nativos](native-ports.md) | já inclui SH-4/FTRV e ZSDK/Lua |
| Codecs, `IMedia`, GLES/ATITC, assets | [Áudio, vídeo e assets](audio-video-assets.md) | foco em ARM11/QDSP-5/NAND |
| IHID, Dragon/Z-Pad/Boomerang | [Controles HID](hid-controllers.md) | guest e host Linux |
| Firmware 1.1.2, vtables, ROMFS/XIP, `zeebo-wiki` | [Engenharia reversa](reverse-engineering.md) | endereços são da firmware 1.1.2 |
| Evidência, licenças, Git/PR | [Evidência e proveniência](testing-provenance.md) | regras de medição e proveniência |
| Proveniência/licença do repo | [NOTICE.md](../NOTICE.md) | SDK proprietário x open source |

## Lacunas conhecidas

- Builds/testes dos frontends **libretro, Android, iOS e Switch** (o texto cita os frontends,
  mas não os fluxos de build e as ferramentas de verificação).
- **Release/atualização** do Zeebx (empacotamento, chave de atualização, `THIRD-PARTY-NOTICES`,
  `.so` + `.info` do libretro) em detalhe.
- **MIDI/soundfont/offload recente** e arquitetura de áudio além do básico de codecs.
- Ferramentas de **otimização de distribuição** (perfis de perfil/tamanho, localização SA1,
  atlas PT-BR, scripts de `pack_enand`).
- Detalhes de **rede/loja** da Z-Wheel e reimplementação do shell além do comportamento de
  applet descrito em [Engenharia reversa](reverse-engineering.md).
- **Z-Pad físico** `1a5c:3033` no host Linux, dois controles simultâneos, rumble e backends
  Windows/macOS — continuam não medidos.
- Validação em **hardware real** de tudo que hoje é conclusão HLE (heap, QDSP-5, Adreno 130,
  IHID físico, NAND).
- Uma revisão humana registrada (`verified`) e uma “passada de similaridade” contra o SDK
  proprietário ainda não foram feitas.

## Primeiro dia no Zeebx (comandos de referência)

Os comandos abaixo vêm do `AGENTS.md` público do Zeebx[^zeebx-emu] e podem mudar; confira o
checkout atual antes de rodar. Os caminhos de saída ficam em `target/release/` ou no diretório
de build que o projeto escolher.

```bash
# ferramentas e requisições de build
python3 ferramentas/prepara_build.py

# frontends desktop
cargo build --release --locked -p zeebx-standalone-egui
cargo build --release --locked -p zeebx-standalone-qt

# testes do núcleo e dos frontends desktop
cargo test --release --locked -p zeebx -p zeebx-standalone-egui -p zeebx-standalone-qt

# subida rápida sem interface
timeout 60 ./target/release/zeebx controles

# headless + core Libretro
cargo build --release --locked -p zeebx-headless -p zeebx-libretro
python3 ferramentas/verifica_core.py target/release/libzeebx_libretro.so
```

- O binário principal de interface é `zeebx-qt` (Qt 6.4+); o `zeebx` do egui é legado.
- O comando de controles aceita `controles` e `controls` em versões recentes; confira
  `--help`/o código do checkout.
- Máquina com pouca RAM: `CARGO_BUILD_JOBS=1`, `free -m` antes, builds pesados no disco de
  trabalho, não em `/` ou `/tmp`.
- Uma mudança de código só está provada quando o teste/gate relevante roda e a saída é
  conferida; “compilou” não substitui teste.

## Como contribuir com cobertura

1. Leia [AGENTS.md](../AGENTS.md) e escolha um conceito de `references/`.
2. Se o tema novo não cabe em um conceito existente, crie outro com frontmatter OKF completo,
   links cruzados, fontes verificáveis, entrada nos dois `index.md` e registro no `log.md`.
3. Rode `python3 scripts/okf_lint.py` e o validador oficial do OKF antes de abrir PR.
4. Se um fato for medição própria sem URL pública, use um recurso `scope:` e diga na footnote
   como reproduzir; não invente URL, commit ou data.

[^zeebx-emu]: ZeebxTeam/zeebx-emu — `AGENTS.md`, `ARCHITECTURE.md`, `docs/implementation/` e `ferramentas/`.
