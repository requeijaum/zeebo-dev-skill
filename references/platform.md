---
type: Reference
title: Plataforma — hardware, BREW 4.0.2 e formatos
description: "Fatos de hardware, modelo de execução BREW, ABI, memória e formatos de arquivo do Zeebo."
tags: [zeebo, brew, hardware, abi, formats]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97 (Zeebo Inc., 2009), §2.1 and ch. 3"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: ARCHITECTURE.md and docs/"
  - id: brew-sdk
    resource: "scope: BREW 4.0.2 SP19 headers and Qualcomm OEM API reference"
    title: "BREW 4.0.2 SP19 SDK"
---

# Plataforma: hardware, BREW 4.0.2 e formatos

## 1. Hardware (fonte: Zeebo Developer Guide 0.97, dumps e pesquisa pública)

Tabela consolidada do Developer Guide[^zeebo-developer-guide], dos headers do SDK[^brew-sdk] e da arquitetura do Zeebx[^zeebx-emu].

| Bloco | Fato |
|---|---|
| Chipset | **Qualcomm MSM7201A** + RTR6280 (RF) + PM7540 (PMIC) |
| CPU de aplicação | **ARM11 / ARM1136** (ARMv6) a 528 MHz + **QDSP-5** |
| CPU de modem | ARM9 + QDSP-4 dentro do MSM7201A |
| GPU | **Adreno 130** (linhagem Imageon Z430) + MDP (composição/scan-out) |
| RAM | 128 MB DDR SDRAM + 32 MB DDR empilhado no SoC |
| NAND | 1 GB compartilhada (firmware, jogos, saves, cache) |
| Vídeo | saída composta PAL-M/NTSC; framebuffer **640×480, 4:3, RGB565** |
| Áudio | MIDI/wavetable 72 vozes, wavetable 512 KiB, 44 kHz; MP3, PCM, ADPCM (`0x0011`), CMX, QCELP |
| 3D | **OpenGL ES 1.0+ Common Profile** via extensão BREW; fixed-point (`GLfixed`) é comum |
| 2D | BREW 2D (`IDisplay`, `IGraphics`, `IBitmap`) |
| I/O | 3× USB 2.0 host (acessórios), 1× USB OTG, SD, RCA, GSM/UMTS |
| SO | **BREW 4.0.2** customizado (Zeebo/TecToy) |
| Entrada | 2 controles USB HID via `IHID`/`IHIDDevice`/`ISignal` |

Boot na NAND: PBL → QCSBL → OEMSBL1/2 → APPSBL → APPS + AMSS. APPS é a firmware BREW
(`1.1.2_APPS.bin`); AMSS é o modem. Para HLE, nada disso roda em runtime — os dumps são ground
truth para disassembly e conferência de ABI.

O guia oficial também diz: **heap de 32 MB** por app (o módulo já carregado dentro dele),
**stack de 32 KB** (threads podem pedir mais), **save do jogo até 64 KB** em
`/mod/<game>/udata/` na NAND (o SD só é documentado para instalação de jogos; escrita em
`fs:/card0/udata` é não provada no console). O guia recomenda 35 FPS exibidos para evitar flicker
em TV; meça Hz lógico e Hz exibido separadamente.

## 2. Modelo de execução BREW

BREW é um ambiente COM-like em C sobre o AEE:

- Toda API é uma interface com **vtable**: `IShell`, `IDisplay`, `IGraphics`, `IBitmap`,
  `IFileMgr`, `IFile`, `ISound`, `ISoundPlayer`, `IMedia`, `IHID`, `IHIDDevice`, `ISignal`,
  `IHeap`, `IFont`, `IImage`, `IWeb`, `INetMgr`…
- O app é uma DLL relocável (`.mod`). O primeiro símbolo de `.text` é **`AEEMod_Load`**, que
  registra o `CreateInstance` do módulo quando o AEE carrega o módulo.
- Instâncias nascem de `ISHELL_CreateInstance(shell, ClassID, &obj)`. O ClassID é um `u32`
  (ex.: Media Player `0x01010EF6`); o `.bid` do projeto declara os ClassIDs próprios.
- **Event-driven, sem `main()`**: `HandleEvent(app, eCode, wParam, dwParam)` recebe
  `EVT_APP_START`, `EVT_APP_STOP`, `EVT_APP_SUSPEND/RESUME`, `EVT_KEY`, `EVT_USER`…; trabalho
  contínuo é timer (`ISHELL_SetTimer`) e `AEECallback`. O app devolve o controle ao AEE a cada
  frame; isso deixa o “frame loop” no host, no HLE.
- Sem libc com I/O ou heap: alocação é `MALLOC`/`FREE`/`REALLOC` do AEE; arquivo é
  `IFileMgr`/`IFile`; não há `stdio`. Construtores globais C++ não rodam automaticamente no
  modelo BREW (e alguns `AEEModGen.c` de vendor também não os chamam).
- O núcleo do app é cooperativo/single-thread; multitasking real é desencorajado.
- O **Zeebo** adiciona `IHID`/`IHIDDevice` + `ISignal`, OpenGL ES 1.x via EGL sobre
  `IDisplay`/`IBitmap`, e matemática fixed-point em boa parte dos jogos.

### HELPERS do AEE

Além das vtables de objeto, módulos dinâmicos usam uma tabela de ponteiros de função entregue
pelo carregador (`MALLOC`, `STRLEN`, `memcpy`, `sprintf`…). O endereço dessa tabela chega em
duas palavras antes da imagem carregada e o stub do `elf2mod` copia para dentro do módulo; por
isso o módulo **não pode ser carregado no endereço 0** e a tabela de helpers precisa dos mesmos
trampolins das vtables. `AEEHelperFuncs` da firmware (`0x10A7440C` no APPS 1.1.2) tem 117
ponteiros Thumb; os helpers puros de string/memória executam código nativo, os acoplados ao
runtime leem TLS/AppContext.

### ABI, vtables e armadilhas

- **A ordem dos slots é ABI.** Use os headers do BREW 4.0.2 SP19 como fonte canônica e confira
  contra a vtable real da firmware (`IFILEMGR_VTBL_Z200.txt`/`vtbl.ods`) quando houver dúvida.
- Em HLE, o truque clássico: vtables em região de endereços-sentinela não mapeada; `BLX` para
  lá gera `FETCH_UNMAPPED`, o endereço codifica `(interface, slot)`, o emulador lê `r0..r3` e
  pilha pela AAPCS e devolve `r0`.
- AAPCS: `this` em `r0`; 4 argumentos incluem `r0` (`this`), logo o 4º parâmetro real fica em
  **`r3`**, não em `[sp]`. Confira aridade no header antes de ler pilha.
- `QueryInterface` precisa devolver objeto válido + `0` **ou** `NULL` + `ECLASSNOTSUPPORT (3)`.
  Devolver `0` com `*ppObj == NULL` derruba `widgets.mod` com salto para vtable nula.
- Em LLE, a lei medida para `IShell`/`IDisplay` do título é `índice = linha do SDK + 2`, mas
  chamadores de widget/forms/btfe indexam `IDisplay` como SDK + 1. Sempre logue
  `(família, slot, LR)` e infira pela forma dos argumentos; veja `reverse-engineering.md`.

## 3. Anatomia de um título

Exemplo real (Z-Wheel, shell OEM, App ID **274755**):

```
mif/274755.mif                  metadados + ícones/boxart
mod/274755/
    tectoy.mod                  binário ARM relocável
    tectoy.sig                  assinatura/autorização
    tectoy.mif                  referenciado dentro do .sig
    tectoy.bar / *.brf          recursos (strings, bitmaps, i18n _pt/_es/_esmx)
    *.qxt / *.qxm / *.qxa       assets QXEngine (textura, modelo, animação)
    *.bmp *.png *.gif *.mp3 *.wav
    preload.xml, uiconfig.xml, tectoy.cfg, tt_prefs.db, rootca.cer
```

O diretório do módulo tem o nome do App ID. O jogo pode ter `.bar`/`.brf` por idioma e bancos
SQLite próprios (`tt_game_info`, `tt_prefs.db`).

### `.mod`

Não é ELF. Produto do `elf2mod` da Qualcomm: ELF ARM com `.text` em base 0, `.data`/`.bss` em
seguida, `AEEMod_Load` como primeiro símbolo de `.text`, linkado com `--emit-relocs`, e
transformado em blob auto-relocável com tabela de relocação embutida. Observado em
`tectoy.mod`:

```
+0x00: 2 branches ARM
+0x08: "BREW" (magic)
+0x0c: versão do formato
+0x10: offset do código/entrada (0x40 num módulo, 0x200 em módulo externo com stub)
+0x18/0x1c: tamanho/offsets de código+dados
+0x40: primeira instrução ARM -> AEEMod_Load
```

Módulo externo com stub `BREW` v1 (`tectoy.mod`): `+0x00..+0x1FF` é stub de relocação
(`magic` em +0, `code_off = 0x200` em +0x18); entrar em `+0` copia palavras de
`[mod_base-8, mod_base-4]` para `[mod_base+0x1F8, mod_base+0x1FC]` e salta para
`mod_base+0x200`. Endereços Ghidra importados em `0x10000` mapeiam para runtime como
`mod_base + (VA_ghidra - 0x10000)`.

O linker script oficial (`elf2mod.x`) força `*.o(.text.AEEMod_Load)` no começo; leia-o antes de
culpar o compilador por offset errado.

### `.mif`

Binário com header e tabela de offsets, seguido de records de tamanhos fixos:

- applet: 20 B (`clsid, 0, app_id, 0, flags`);
- dependência de classe: 8 B (`clsid, 0`);
- privilégios: 4 B (máscara; `0x07AF` inclui `PL_FILE`, omite `PL_SHARED_WRITE`).

`AEECLSID_CARD0_ACCESS = 0x0101414E` é o que concede `fs:/card0/`. Em applets completos
testados no hardware, o `.mif` costuma ser resource-table (título, ícones 64×64 e 16×16, módulo,
applet, dependências). `cifc` 7.10 (Toolset, sob Wine) gera o `.mif`: o bloco que vira
dependência é **`Dependencies { ... }` no topo do `.cif`**; `deps = { ... }` dentro de `Applet`
é ignorado silenciosamente. Confira os bytes com `cifc -input_mif x.mif -pre x.cif`.

O `.mif` precisa estar ao lado do `.mod` com o mesmo basename e ClassID coerente com o `.bid`;
`zeebx` descobre o applet a criar por ele.

### `.sig`, `.bar`/`.brf`, QXEngine, GGZ

- `.sig`: autorização/assinatura de execução; contém o nome do `.mif`. Emuladores HLE costumam
  ignorar a verificação criptográfica, mas o arquivo faz parte do pacote em muitos títulos.
- `.bar`/`.brf`: resource files BREW (strings, bitmaps, i18n); `.brf` aparece por idioma.
- `.qxt/.qxm/.qxa`: assets da **QXEngine** (engine 3D da Qualcomm distribuída com o SDK do
  Zeebo). É código ARM normal ligado ao app; roda no JIT se as APIs BREW abaixo existirem.
- `.ggz`/GGZ: arquivos de assets comprimidos usados por vários jogos; há unpackers abertos
  (ex.: `TuxbrewTools`/`ggzbrewtools`, `ggzupk.py` do OpenZeebo). Não confie em layout sem
  conferir contra o arquivo real.

## 4. Segurança do console (só importa para hardware real)

- Cada console tem um `61u.key` de 14 caracteres que ativa o modo dev via SD; era gerado por
  ferramenta interna e não vazou. O caminho conhecido é extrair do console (JTAG) ou usar
  console desbloqueado.
- Assinatura digital de código é o mecanismo do BREW MP; emulador HLE ignora.
- Dumps de NAND, bootloaders modificados e chaves **não** entram neste repo nem em git público.

## 5. O que é “fato” aqui

Fatos de especificação vêm do Developer Guide 0.97 e dos headers do SDK 4.0.2 SP19; fatos de
formato vêm de dumps e do `elf2mod`; fatos de comportamento vêm de medição. Onde o documento
antigo contradiz o código atual, o código atual ganha — e a skill deve ser corrigida.

## Relacionados

- [Emuladores](emulators.md) — como essas APIs e formatos viram runtime HLE/LLE.
- [Toolchain](toolchain-mod.md) — como os formatos `.mod`/`.mif` são produzidos e revertidos.
- [Controles HID](hid-controllers.md) — a extensão de entrada do Zeebo sobre BREW.
- [Cobertura e primeiro dia](coverage-and-start.md) — onboarding e lacunas.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 (Zeebo Inc., 2009), §2.1 e cap. 3.
[^brew-sdk]: Headers do BREW 4.0.2 SP19 e API Reference OEM.
[^zeebx-emu]: Repositório Zeebx: ARCHITECTURE.md e docs/.
