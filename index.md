---
okf_version: "0.3"
title: Zeebo Dev Skill
description: "Conhecimento compilado e método para desenvolvimento, emulação, engenharia reversa e portabilidade no Zeebo/BREW 4.0.2."
license: MIT
---

# Zeebo Dev Skill

Este repositório é ao mesmo tempo uma **skill de agente** (Claude Code, Hermes, Codex) e um
**bundle OKF v0.3** navegável. Comece por `SKILL.md` se for executar uma tarefa; leia os
conceitos abaixo sob demanda.

# Skill

* [SKILL.md](SKILL.md) — skill de entrada: regras, receitas, pitfalls e roteamento para as referências.

# Referências (conceitos OKF)

## Fundamentos

* [Plataforma](references/platform.md) — fatos de hardware, modelo BREW, ABI, memória e formatos.
* [Emuladores](references/emulators.md) — HLE × LLE, arquitetura do Zeebx, CPU, determinismo e release.

## Construção e portabilidade

* [Toolchain](references/toolchain-mod.md) — SDK BREW, `.mod`, `.mif`, elf2mod/cifc, ZSDK e Ghidra.
* [Ports nativos](references/native-ports.md) — M0/M1, áudio, memória, coroutines e lições de ports.
* [Áudio, vídeo e assets](references/audio-video-assets.md) — codecs, `IMedia`, MIDI, GLES/ATITC e NAND.

## Entrada e investigação

* [Controles HID](references/hid-controllers.md) — IHID, `hid_devices.cfg`, Dragon, Z-Pad e Boomerang.
* [Engenharia reversa](references/reverse-engineering.md) — vtables, ROMFS/XIP, LLE, Ghidra e `zeebo-wiki`.

## Qualidade e método

* [Evidência e proveniência](references/testing-provenance.md) — escada de evidência, licenças e Git/PR.

# Governança e navegação

* [AGENTS.md](AGENTS.md) — esquema e operações de manutenção do wiki (ingest, query, lint, write gates).
* [README.md](README.md) — instalação como skill e visão geral do repositório.
* [log.md](log.md) — histórico cronológico de mudanças do bundle.
* [references/index.md](references/index.md) — índice da pasta `references/`.
* [LICENSE](LICENSE) — licença MIT do conteúdo e das ferramentas deste repo.
