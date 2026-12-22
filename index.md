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

* [Plataforma](references/platform.md) — Fatos de hardware, modelo de execução BREW, ABI, memória e formatos de arquivo do Zeebo.
* [Emuladores](references/emulators.md) — Comparação HLE × LLE, arquitetura do Zeebx, backends de CPU, determinismo e release.

## Construção e portabilidade

* [Toolchain](references/toolchain-mod.md) — SDKs BREW, receita de compilação/empacotamento `.mod`, `.mif`, ZSDK, elf2mod/cifc e Ghidra.
* [Ports nativos](references/native-ports.md) — Método de port de jogos/decomps para `.mod` ARM11: marcos M0/M1, áudio, memória, coroutines e gates.
* [Áudio, vídeo e assets](references/audio-video-assets.md) — Codecs e `IMedia`, MIDI, GLES/ATITC, vídeo FMV e otimização de assets para a NAND de 1 GB.

## Entrada e investigação

* [Controles HID](references/hid-controllers.md) — IHID, `hid_devices.cfg`, VID/PID dos controles oficiais, Dragon/Z-Pad no Linux e Boomerang real.
* [Engenharia reversa](references/reverse-engineering.md) — ABI/vtables, ROMFS/XIP da firmware 1.1.2, LLE, Ghidra, comportamento de shell e regras do `zeebo-wiki`.

## Qualidade e método

* [Evidência e proveniência](references/testing-provenance.md) — Escada de evidência, determinismo, licenças/proveniência, ambiente de build e disciplina de Git/PR.

## Onboarding e manutenção

* [Cobertura e primeiro dia](references/coverage-and-start.md) — Mapa do que este bundle cobre, o que ainda falta e comandos iniciais para construir e testar o Zeebx.

# Governança e navegação

* [AGENTS.md](AGENTS.md) — esquema e operações de manutenção do wiki (ingest, query, lint, write gates).
* [README.md](README.md) — instalação como skill e visão geral do repositório.
* [CONTRIBUTING.md](CONTRIBUTING.md) — fluxo de contribuição, gates e regras de proveniência.
* [NOTICE.md](NOTICE.md) — proveniência, materiais proprietários/open source e limites da licença.
* [log.md](log.md) — histórico cronológico de mudanças do bundle.
* [references/index.md](references/index.md) — índice da pasta `references/`.
* [LICENSE](LICENSE) — licença MIT do conteúdo e das ferramentas deste repo.
