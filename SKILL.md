---
name: zeebo-dev
description: Use when working on Zeebo/BREW emus, .mod, HID, ports, RE.
version: 0.3.0
author: Rafael Requião (requeijaum), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    category: project-specific
    tags: [Zeebo, BREW, emulation, reverse-engineering, porting]
    related_skills: [zeebo-hle-ecosystem, zeebo-brew-mod-decompile-rebuild, zeebo-hid-controller-support]
---

# Zeebo Dev Skill

Skill de entrada para trabalhar com o Zeebo e o Qualcomm BREW 4.0.2: emulação HLE/LLE,
toolchain `.mod`/`.mif`, ports nativos, áudio/vídeo/assets, controles USB HID e engenharia
reversa. O detalhe vive nos conceitos de `references/` (bundle OKF v0.3 navegável por
`index.md`); este arquivo é o roteador e as regras que não podem se perder. O estado real de
branch/testes vive no checkout do projeto alvo, não aqui.

## When to Use

- Use ao mexer em `zeebx-emu`/`zeebx-core`, emuladores HLE ou LLE do Zeebo, `.mod`/`.mif`,
  toolchain BREW, ports de jogos/decomps, áudio/vídeo/assets, controles USB HID, RE de
  firmware/ABI ou docs/PRs do ecossistema.
- Use quando um colega novo pergunta “por onde começo”, “isso roda no hardware?”, “como compilo
  um `.mod`?” ou “como testo áudio/input?” — o roteiro inicial está em
  [coverage-and-start.md](references/coverage-and-start.md).
- Não use para consoles fora do Zeebo/BREW (PS1, PS2, Saturn, Dreamcast nativos) nem para
  tarefa genérica de Rust/C++ sem relação com BREW.

## Prerequisites

- O checkout e os docs do projeto alvo (`AGENTS.md`, `ARCHITECTURE.md`, `docs/`); confirme
  branch/remote e estado atual antes de citar fato ou número.
- Ferramentas conforme a tarefa: `git`, `gh`, `arm-none-eabi-*` e/ou Rust; Qt 6.4+ para o
  frontend Qt; Wine para `elf2mod.exe`/`cifc.exe`; Ghidra 12.1 + JDK 21 para RE; Python 3 +
  PyYAML para o lint do bundle.
- Exemplos de shell aqui são majoritariamente Linux (evdev, `/dev/hidraw`, qemu, Wine); em
  outro SO adapte os comandos. Nada de ROM, firmware, SDK proprietário, segredo ou caminho
  pessoal no diff; builds pesados no disco de trabalho designado.

## How to Run

- Como skill: clone o repo em `~/.claude/skills/zeebo-dev` (Claude Code) ou crie um symlink em
  `~/.hermes/skills/project-specific/zeebo-dev` (Hermes); veja `README.md`.
- Como wiki/OKF: leia `index.md` → escolha o conceito pela `description` → abra só o arquivo
  relevante em `references/`. Cada conceito tem `sources`, links cruzados e `status`.
- Antes de editar: `git status --short`, `git branch -vv`; depois rode
  `python3 scripts/okf_lint.py` e, se disponível, o validador oficial OKF v0.3 (CI).
- Para manter o wiki: `AGENTS.md` define schema, ingest/query/lint e write gates.

## Quick Reference

| Preciso de... | Leia |
|---|---|
| hardware, BREW, ABI/vtables, memória, formatos | [references/platform.md](references/platform.md) |
| HLE × LLE, arquitetura do Zeebx, CPU, determinismo | [references/emulators.md](references/emulators.md) |
| compilar/reverter `.mod`, `.mif`, SDKs, ZSDK, Ghidra | [references/toolchain-mod.md](references/toolchain-mod.md) |
| port nativo/decomp, M0/M1, coroutines, memória, CNK | [references/native-ports.md](references/native-ports.md) |
| áudio, vídeo, GLES/ATITC, otimizar assets | [references/audio-video-assets.md](references/audio-video-assets.md) |
| IHID, `hid_devices.cfg`, Dragon/Z-Pad/Boomerang | [references/hid-controllers.md](references/hid-controllers.md) |
| firmware, ROMFS/XIP, LLE, Z-Wheel, `zeebo-wiki` | [references/reverse-engineering.md](references/reverse-engineering.md) |
| evidência, testes, licenças, Git/PR | [references/testing-provenance.md](references/testing-provenance.md) |
| cobertura, lacunas, primeiro dia no Zeebx | [references/coverage-and-start.md](references/coverage-and-start.md) |

Comandos de shell são exemplos; execute via `terminal` adaptando caminho/branch. Ferramentas
nativas do Hermes devem ser chamadas pelo nome (`read_file`, `search_files`, `terminal`,
`patch` etc.), não por utilitários shell equivalentes.

## Procedure

### Regras que não se negociam

1. **Proveniência e licença.** Zeebx é GPL-2.0-or-later; Zeebulator GPLv3; Zeemu GPL-3.0;
   curupira MIT; ZSDK sem arquivo de licença; SDK/documentação do Zeebo/BREW são proprietários
   e usados só como referência. Não copie código entre licenças incompatíveis; não redistribua
   SDK, firmware, ROMs, binários ou assets OEM. Veja [NOTICE.md](NOTICE.md).
2. **Afirmação vem com medida.** “Compila”, “abre” e “retorno 0” não provam render, áudio,
   input nem jogabilidade; prove com pixels, WAV, log, hash ou memória. Se não mediu, escreva
   “não medido”.
3. **HLE não é hardware.** Resultado no emulador é “em zeebx” até prova no console; heap,
   QDSP-5, Adreno 130, IHID físico e NAND não são exercitados igualmente.
4. **Escopo e Git.** Sem commit/push/PR sem pedido; branch/worktree própria; o checkout do
   usuário fica intacto. Não mexa em segredo nem em histórico sem autorização.
5. **Recursos são parte do teste.** Heap BREW: **32 MiB com o `.mod` dentro**; stack padrão
   32 KiB; save documentado até 64 KiB em `/mod/<app>/udata/`. Em máquina apertada:
   `CARGO_BUILD_JOBS=1`, `free -m` antes, builds no disco de trabalho (não `/`/`/tmp`).

### Plataforma em uma tela

MSM7201A (ARM1136 ARMv6 @528 MHz + QDSP-5, Adreno 130, 128+32 MB RAM, 1 GB NAND) rodando
**BREW 4.0.2**; tela 640×480 RGB565; entrada por `IHID`/`IHIDDevice` (dois pads USB HID);
áudio MIDI/wavetable, MP3, PCM, IMA ADPCM; GLES 1.0+ via EGL. O app é `.mod` event-driven
(`AEEMod_Load`, `HandleEvent`, timers), sem `main()`/libc. **HLE** reimplementa BREW e
intercepta vtables em endereços-sentinela; **LLE** boota a firmware real `1.1.2_APPS.bin`.
A ordem dos slots de vtable é ABI. Detalhe: [platform.md](references/platform.md) e
[emulators.md](references/emulators.md).

### Roteiro por tarefa

- **Mexer no Zeebx/HLE**: leia [emulators.md](references/emulators.md). Trabalhe em worktree
  a partir de `upstream/development` (`ZeebxTeam/zeebx-emu`), não no `dev` do fork. Cuidado com
  `CARGO_TARGET_DIR` compartilhado entre worktrees (pode rodar binário do outro checkout);
  `zeebx run`/`bench` não passam pela `Session`; save state antigo sobrescreve o `.mod` novo
  em RAM; compare execuções com o cache de extração aquecido. Mais em
  [emulators.md](references/emulators.md) e [coverage-and-start.md](references/coverage-and-start.md).
- **Decompilar/rebuildar `.mod`**: leia [toolchain-mod.md](references/toolchain-mod.md).
  `.mod` não é ELF; primeiro símbolo de `.text` é `AEEMod_Load`; SDK BREW 4.0.2 SP19 (não SDK
  MP); `elf2mod`/`cifc` sob Wine; no `.cif` a dependência é o bloco top-level
  `Dependencies { ... }`, não `deps` dentro de `Applet`; `.mif` ao lado do `.mod` com o mesmo
  ClassID. Valide código novo em boot limpo.
- **Port nativo/decomp**: leia [native-ports.md](references/native-ports.md). Prove M0
  (applet mínimo), M1 (IFile/assets) e sonda de áudio antes de linkar o jogo; mantenha código
  upstream separado da camada de plataforma; coroutine para loop bloqueante com BREW/GL só na
  pilha do applet; audite `sizeof` no ABI ARMv6 antes de assumir os 32 MiB.
- **HID/controles**: leia [hid-controllers.md](references/hid-controllers.md). Guest vê
  `IHID::GetDeviceInfo` com VID/PID: Dragon `1eaa:0135`, Z-Pad `1a5c:3033`, Boomerang
  `15a2:0003`; o tipo/UID de joystick é o mesmo. No host Linux o Dragon expõe
  `BTN_JOYSTICK..BTN_BASE6` (288–299) e precisa de mapping SDL; Boomerang real exige relatório
  de ativação no hidraw. Z-Pad físico e rumble seguem não medidos.
- **LLE/firmware/RE**: leia [reverse-engineering.md](references/reverse-engineering.md). Antes
  de criar shim, veja se a classe está no ROMFS/XIP (`forms.mod`, `widgets.mod`, `isql.mod`…);
  a lei medida é `vtable index = SDK row + 2` para o título, com exceção de widget/forms/btfe
  (`IDisplay` como SDK row + 1) — confirme por `(família, slot, LR)`; `CreateInstance` limpa
  `*ppObj`, usa scratch por profundidade e trata `rc == 0 && NULL` como falha; `QueryInterface`
  devolve objeto válido + 0 ou `NULL` + `ECLASSNOTSUPPORT`.
- **Áudio/vídeo/assets**: leia [audio-video-assets.md](references/audio-video-assets.md).
  `SetMediaData`/`Play` retornando sucesso não prova som; capture WAV e compare; `MM_STATUS_DONE`
  com `nCmd == MM_CMD_SETMEDIAPARM` não é fim de música; GLfixed/ATITC/alinhamento de upload
  têm regras próprias; assets e NAND são 1 GB compartilhada.
- **Docs/PR/processo**: leia [testing-provenance.md](references/testing-provenance.md). PR body
  com Summary, Verification real e “not measured”; em CI `workflow_dispatch`, “sem checks” não
  é falha; `gh pr edit` pode falhar em silêncio, use REST e confira o body.

## Pitfalls

- Tratar `.mod` como ELF, usar SDK BREW MP no lugar do 4.0.2 SP19, compilar com `-fPIC` ou VFP,
  ou linkar libc completa → rejeição no `elf2mod` ou trap em runtime.
- Errar a ordem de slots de vtable lê lixo silenciosamente; confirme por argumentos/aridade e
  contra firmware/headers.
- Suspender/retomar sem recriar timers/objetos; não inicializar campos em `EVT_APP_START`;
  coroutine chamando BREW/GL na própria pilha.
- Heap de 32 MiB com o módulo dentro: structs e caches de recomp comem dezenas de MiB e o
  `malloc` falha em silêncio; meça `sizeof` no alvo e pagine ROM por `IFile`.
- Copiar código entre licenças incompatíveis ou commitar ROM/firmware/SDK/asset OEM; `NOTICE.md`
  separa o que é MIT do que é referência proprietária/open source.
- Confiar em save state antigo para validar rebuild ou em cache frio para comparar
  determinismo; os dois mascaram a mudança.
- `GetNextButtonEvent` vazio é `EFAILED` no HLE e `AEE_ENOMORE (47)` no header; `GetConnectedDevices(0)`
  pode retornar 0 no zeebx; `QueryInterface` do zeebx devolve o mesmo ponteiro para todo IID.
- Achar que a Z-Wheel é o volante: Z-Wheel (`tectoy.mod`, app 274755) é o shell/loja OEM.
- Rodar builds concorrentes/pesados em `/` ou `/tmp` cheios ou em máquina sem RAM; use o disco
  de trabalho e `CARGO_BUILD_JOBS=1`.
- Documentar “não medido” como fato; mantenha lacunas explícitas (Z-Pad físico, hardware,
  backends Windows/macOS, dois controles, rumble).

## Verification

- [ ] Branch/worktree própria; `git status` limpo; sem ROM/firmware/SDK/segredo/caminho pessoal.
- [ ] Build/teste realmente rodado e saída conferida (tempo, nomes/contagem de testes, filtro),
      não só `exit 0`; HLE rotulado como HLE e não medido listado.
- [ ] Evidência proporcional: teste unitário, frame/hash/screenshot, WAV/energia, log serial ou
      memória/stack medidos.
- [ ] Docs/AGENTS/PR body atualizados; mudança de API com doc + teste; `references/` e índices
      coerentes com o que foi descoberto.
- [ ] `python3 scripts/okf_lint.py` retorna `errors: 0`; se editou conceito, atualizou
      `generated.at`, `sources`, footnotes, links, `index.md`/`references/index.md` e `log.md`.
- [ ] O validador oficial OKF v0.3 também passou (no CI); `status`/`verified` só mudaram com
      revisão humana real.

## References

Leia sob demanda; cada arquivo é um conceito OKF com fontes, links cruzados e `status: draft`
até revisão humana.

| Arquivo | Assunto |
|---|---|
| `references/platform.md` | Hardware, BREW 4.0.2, ABI/vtables, memória, `.mod`/`.mif`/`.sig`/`.bar`, formatos |
| `references/emulators.md` | HLE × LLE, arquitetura do Zeebx, CPU, determinismo e save states |
| `references/toolchain-mod.md` | ARM/BREW, `elf2mod`/`cifc`, SDK/ZSDK, Ghidra, módulo de build |
| `references/native-ports.md` | Port nativo/decomp, M0/M1, áudio, memória, coroutines, CNK |
| `references/audio-video-assets.md` | Codecs/`IMedia`, MIDI, GLES/ATITC, vídeo, otimização de assets |
| `references/hid-controllers.md` | IHID, `hid_devices.cfg`, Dragon/Z-Pad/Boomerang, evdev/SDL |
| `references/reverse-engineering.md` | Ghidra, vtables, ROMFS/XIP, LLE, Z-Wheel, `zeebo-wiki` |
| `references/testing-provenance.md` | Evidência, testes, determinismo, licenças, Git/PR |
| `references/coverage-and-start.md` | Cobertura, lacunas e primeiro dia no Zeebx |

Índice: [index.md](index.md) · manutenção: [AGENTS.md](AGENTS.md) · contribuição:
[CONTRIBUTING.md](CONTRIBUTING.md) · licença/proveniência: [NOTICE.md](NOTICE.md) · histórico:
[log.md](log.md).
