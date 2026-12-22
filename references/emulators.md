---
type: Reference
title: Emuladores — HLE, LLE e o ecossistema
description: "Comparação HLE × LLE, arquitetura do Zeebx, backends de CPU, determinismo e release."
tags: [zeebo, emulation, hle, lle, zeebx, architecture]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: ARCHITECTURE.md and docs/implementation"
  - id: zeebx-core
    resource: https://github.com/ZeebxTeam/zeebx-core
    title: "Zeebx core library"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki and firmware notes"
  - id: project-measurements
    resource: "scope: HLE/LLE project measurements and regression harness logs (2026)"
    title: "Project measurements"
---

# Emuladores: HLE, LLE e o ecossistema

Arquitetura e comandos do Zeebx vêm do repositório e docs oficiais[^zeebx-emu] e do core[^zeebx-core]; a comparação com a firmware e o harness usa notas da wiki[^zeebo-wiki] e medições do projeto[^project-measurements].

## 1. Dois caminhos, dois propósitos

| | HLE (reimplementar BREW) | LLE (bootar firmware) |
|---|---|---|
| O que roda | binário ARM do jogo num core emulado; APIs BREW são atendidas no host | firmware real (`1.1.2_APPS.bin` + `1.1.2_AMSS.bin`) em ARM11 + ARM926 |
| Precisa de NAND/AMSS | não | sim (questão legal/distribuição) |
| Emula SoC/GPU/DSP/modem | não | sim (ou muito mais dele) |
| Esforço até “algo roda” | meses | anos |
| Precisão | depende da fidelidade das APIs | alta, limitada pelo que o modelo de hardware cobre |
| Uso prático | jogar e testar títulos | ground truth de ABI/comportamento, wiki, bring-up |

A estratégia do Zeebx é HLE. A firmware dumpada serve como **referência de disassembly** para
saber o que uma API faz quando o header é ambíguo, não como dependência de runtime.

HLE tem duas armadilhas filosóficas:

1. **UI larga não é playability.** Um emulador com 50 interfaces implementadas pode rodar menos
   jogos do que outro com 13 módulos bem feitos. Meça “jogo X chega ao menu / desenha quadro /
   responde a input / toca áudio”, não número de classes.
2. **HLE não é hardware.** Sucesso no emulador não prova heap de 32 MiB, GPU Adreno 130, QDSP-5
   nem IHID físico. Quem for publicar resultado deve rotular “em zeebx” ou “no console”.

## 2. Ecossistema de emuladores HLE (panorama)

| Emu | Autor/origem | Linguagem/base | Notas |
|---|---|---|---|
| **Zeebx** | ZeebxTeam | Rust, Dynarmic (A32) e interpretador para wasm32 | Emulador público de referência; varredura de 2026: 45–48 de ~62 títulos rodam e desenham; rasterizador software GLES 1.1; frontends Qt, egui/CLI, headless, libretro, Android, iOS, Switch |
| **Zeebulator** | fork de trabalho do grupo (base de marcelotanisho) | C++ | Base de pesquisa; dois backends de CPU (interpretador e Dynarmic); testkit de regressão com frames congelados |
| **Zeemu** | mrpostiga | C++ ~44k | Muitas interfaces no papel; playability não provada; GPL-3.0 |
| **Infuse** | Tuxality | C++ fechado, Dynarmic | Só binário; alguns jogos jogáveis; útil como **oráculo de comportamento** black-box |
| **curupira** | independente | HLE irmão (MIT) | Estudar comportamento; **nunca copiar código** para projetos GPL-2.0 |

Além deles, `zeebo-lle` é o projeto de LLE da firmware. O ecossistema se cruza: macros, tabelas
e fatos circulam, mas as licenças não. Guarde a origem de cada fato e não copie implementação
entre licenças incompatíveis.

## 3. Arquitetura do Zeebx (o que saber antes de abrir o código)

- `ARCHITECTURE.md` é a visão oficial; `docs/implementation/` tem um doc por subsistema.
- **Trampolim**: vtables em endereços-sentinela não mapeados; `FETCH_UNMAPPED` decodifica
  `(interface, slot)` via `brew/aee.rs`; `Machine::dispatch` executa a implementação nativa e
  devolve `r0`; o retorno usa `lr` sentinela. Não há stub ARM nem tabela de saltos no guest.
- **CPU**: trait `CpuBackend` (`cpu/mod.rs`). Nativo usa **Dynarmic** (A32, ARMv6K); wasm32 usa
  interpretador (Dynarmic não compila para WebAssembly). Unicorn foi removido.
- **Camadas**: `frontends/*` → `Session` → `Machine` → `CpuBackend`; `Machine` não sabe de
  janela; `Session` é um jogo em execução (velocidade, medição, frontends). `Session::step`
  devolve o controle à UI a cada fatia; Dynarmic é preso à linha onde nasceu (JIT na mesma
  thread da interface).
- **Módulos**: `loader/` (`.mod`, `.mif`, `.bar`, `.zip`), `brew/` (AEE, slots, helpers, heap,
  objects, cformat, fmath, crypto, sql, vfs), `video/` (rasterizador GLES 1.1, GS, ATC,
  paltex, display, font, icon, gif), `audio/` (mixer, WAV, MP3, MIDI), `input/`, `session`,
  `ui/` (biblioteca, settings, saves, acervo, i18n — alguns módulos de `ui/` são usados pelo
  **núcleo**, não só pela janela), `machine/*` (um arquivo por interface BREW).
- **GLES**: rasterizador de software para OpenGL ES 1.1, incluindo fixed-point; manter
  reprodução bit a bit é decisão deliberada. Backend de GPU real custa essa garantia.
- **Features**: `desktop` (eframe/gilrs/minifb/Discord…), `audio` (cpal; Android via Oboe),
  `gl` (sem host), `gpu` (glutin; implica `gl`), `soundfont` (MIDI por rustysynth). **O core
  Libretro não linka biblioteca de host**; `libretro.yml` cobra com `ldd`. Antes de pôr
  `#[cfg(feature = "desktop")]`, pergunte se é mesmo de desktop: gates errados já quebraram o
  Android, que só monta na tag.
- **Determinismo**: o quadro é reproduzível bit a bit **com o mesmo estado de cache de
  extração**. A mesma ROM com cache quente dá o mesmo número de instruções; com cache recém
  extraído pode dar uma `CreateInstance` a mais e heap deslocado 64 bytes. Aqueça o cache antes
  de comparar. A hipótese do manifesto `.zeebx-pacote` foi testada e rejeitada; não invente
  causa sem medir.
- **Save state** `.zbxstate`: serializa `mem.module` inteiro e exige o mesmo `module.len()`;
  restaurar state antigo sobrescreve o código do `.mod` recém-compilado. Valide rebuild em boot
  limpo.
- **CLI `run`/`bench` vs `Session`**: `run`/`bench` parseiam o módulo direto no `Machine` sem
  passar pela `Session`; hooks de `Session` (patch, opções) não valem nesses comandos. Para
  smoke testar hook use `zeebx session <pkg> --seconds=N` e teste também o caminho desligado.
- **Build/teste prático**:
  - worktree própria a partir de `upstream/development`;
  - `CARGO_BUILD_JOBS=1` em máquina de pouca RAM; `free -m` antes;
  - não compartilhe `CARGO_TARGET_DIR` entre worktrees sem `touch src/lib.rs` e conferir o
    tempo/nomes de teste (o Cargo pode dizer `Finished` e rodar binário de outro worktree);
  - `cargo test --release --locked -p zeebx --lib`; Qt precisa de Qt 6.4+ (`qmake6`);
  - `zeebx-core` é repo irmão; para patch local, case a versão e rode `cargo update -p
    zeebx-core`, e remova o `[patch.crates-io]` antes do PR;
  - headless: `ZEEBX_GPU=0`, `--dump-gl`, `--shots`, `--keys=ms:key[:duração]`, `--serial`,
    `--dump-audio`, `--no-end-of-life` conforme o repo.

## 4. LLE: arquitetura da firmware (`1.1.2_APPS.bin`)

O projeto `zeebo-lle` roda a firmware real em Unicorn ARM/Thumb. Fatos que economizam dias:

- **ROMFS/XIP**: `ConstFile` tem 178 ponteiros em `0x11424B9C..0x11424E64`; cada descritor de
  24 bytes é `{path_va, 0, payload_size, prefix_size, total_size, data_va}`. Vários módulos
  BREW já estão **embutidos** na firmware como XIP, não faltam na NAND: `forms.mod`,
  `widgets.mod`, `isql.mod` (SQLite3 nativo), `qcsans_ttf.mod`, `icontrols.mod`, `imenu.mod`,
  `framewidget.mod`, `tectoy.ttf`, `aeecontrols.bar`. Antes de escrever shim, veja se está lá.
- **Prefixo XIP/BREW v1**: módulo XIP tem `prefix_size = 8` com `[data_va] = 0x00010000` e
  `[data_va+4] = 0x10A7440C`, entrada ARM `AEEMod_Load` em `code_va = data_va+8` (entra em
  Thumb via `add ip, pc, #1; bx ip`). Módulo externo `BREW` v1 tem stub de `0x200` bytes.
- **Mapa de memória**: não mapeie módulo externo abaixo de `0x14EA0000` com os PT_LOAD do
  APPS; `seg12` BSS cobre `0x1140C000..0x14903000`; use `0x16000000+` para evitar `UC_ERR_MAP`.
- **Helper table** em `0x10A7440C` (117 ponteiros Thumb): helpers de string/memória executam
  nativos; `MALLOC`/`FREE`/`DBGPRINTF`/`GETUPTIMEMS`/`GETAPPINSTANCE`/`GET_ACTIVE_ISHELL`
  dependem de TLS (`[0xFF000FF0] -> +4 -> +8 = pIEnv`) ou AppContext.
- **CLSIDs do core (BREWv4)** em `0x113DB660`/`0x10C3A018`/`0x10C38584`: `0x01001001` DISPLAY,
  `0x01001002` HEAP, `0x01001003` FILEMGR (não troque! `isql.mod` chama IHeap com offsets de
  IFileMgr se você trocar), `0x01001011` IConfig, `0x01006C05` ZEEBOMCP, `0x01011810` ICM,
  `0x01012786..88` fontes de sistema, `0x0100104F` IVectorModel.
- **Ordem de `CreateInstance`**: primeiramente o núcleo próprio (`DISPLAY`, `HEAP`, `FILEMGR` +
  construtores OEM), depois cada módulo ROM em ordem, e só então stub para o que nenhum módulo
  implementou. Delegar antes de stubbar faz o construtor OEM real rodar (ex.: `IConfig`,
  `ZEEBOMCP`). O probe de cada módulo precisa ser **sem efeito colateral**: `*ppObj = 0` antes,
  ponteiro scratch por profundidade de chamada (um módulo escreve `0` no que recebe quando não
  implementa). `rc == 0 && obj == NULL` é falha; construtor OEM pode ser dependente de tempo e
  precisar de retry — teste o estado (`icm-created`), não só o log.
- **Classes ausentes no ROM**: `0x0102FA3E` não é exportada por nenhum dos 7 módulos XIP; um
  stub só é legítimo depois que o loop de delegação retornou `ECLASSNOTSUPPORT`.
- **Registro de classes** `0x10C3A018..`: registros de 16 bytes `{clsid, flags, 0, ctor}`
  (ICM `0x10CA68D1`, ZEEBOMCP `0x11085CB9`, system control `0x01006C02` → `0x10E9F93F`).
- **Limites atuais**: `--boot-appmgr` ainda não chega ao AppMgr; `--applet=<mod>` é roteado para
  um runner específico (não é validador genérico de `.mod`); `--efs2-ls` varre ~69k dirents mas
  extração de payload está em quarentena. Não prometa o que não foi gateado.
- **Testes/gates**: toda mudança de LLE deve vir com gate reproduzível; se usar `zeebo-wiki`,
  consulte e atualize a wiki no fim (seção própria em `reverse-engineering.md`).

## 5. Harness de regressão e oráculo

- Capture frames headless determinísticos via canvas/NDJSON ou `--dump-gl`/`--dump`; hash SHA-256
  do framebuffer PPM é barato e distingue regressão de variação visual.
- Compare **checkpoints abaixo do plateau headless**; além dele o guest ocioso é não
  determinístico (varia).
- Um oráculo externo (binário fechado/emulador de referência) pode gerar verdade de
  comportamento; trate-o como caixa-preta, não copie código.
- Para áudio, capture WAV e compare energia/correlação/forma de onda; para input, assuma que
  teclado sintético prova HLE, não IHID físico; para performance, meça com instrumentação
  própria (tempo de parede + número de instruções + buffers/quadros), não com “parece mais
  rápido”.

## 6. Commit, versão e release (Zeebx)

- Branch de integração oficial é `upstream/development` (`ZeebxTeam/zeebx-emu`), não `dev`.
- `Cargo.lock` versionado; CI usa `--locked`; membro novo de workspace entra no lock no mesmo
  commit. Mudou dependência, rode `ferramentas/avisos_de_terceiros.py` e commite o
  `THIRD-PARTY-NOTICES.txt`.
- O `.so` do core e `zeebx_libretro.info` andam em par; campos de capacidade do `.info` têm de
  casar com a ABI. `ferramentas/verifica_core.py` abre a biblioteca com `dlopen` e chama a ABI
  (não é `nm`): pega dependência que faltou no link.
- Chave pública de `src/ui/atualizacao.rs` e segredo de assinatura da release andam em par;
  trocar um sem o outro recusa toda atualização automática.
- Nome do binário CLI é `zeebx`; mensagens de commit do zeebx são frase declarativa em
  português, sem prefixo conventional no histórico recente.

## Relacionados

- [Plataforma](platform.md) — BREW 4.0.2, ABI e formatos que o emulador implementa.
- [Toolchain](toolchain-mod.md) — build/teste de `.mod` e ferramentas de RE.
- [Evidência e proveniência](testing-provenance.md) — como medir e registrar o que foi verificado.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^zeebx-emu]: ZeebxTeam/zeebx-emu — ARCHITECTURE.md, docs/implementation, features e frontends.
[^zeebx-core]: ZeebxTeam/zeebx-core — biblioteca do núcleo.
[^zeebo-wiki]: requeijaum/zeebo-wiki — notas de firmware e plataforma.
[^project-measurements]: Medições e logs de regressão dos projetos HLE/LLE (2026).
