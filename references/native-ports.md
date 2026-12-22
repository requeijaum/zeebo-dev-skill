---
type: Playbook
title: Ports nativos e decomps para Zeebo
description: "Método de port de jogos/decomps para .mod ARM11: marcos M0/M1, áudio, memória, coroutines e gates."
tags: [zeebo, brew, porting, decomp, arm11, playbook]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator"
  - id: port-measurements
    resource: "scope: Zeebo ports build/test logs and measurements (SA1, SA2, RSDK, Daytona, CvS2; 2026)"
    title: "Port measurements"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
---

# Ports nativos e decomps para Zeebo

Este é o método geral aprendido nos ports de Sonic Adventure 1/2, Sonic Mania (RSDKv5),
Daytona USA (Model 2) e CvS2. Combina limites do Developer Guide[^zeebo-developer-guide],
medições dos ports[^port-measurements], notas da wiki[^zeebo-wiki] e comportamento do
Zeebx[^zeebx-emu]. Cada projeto tem particularidades; o que se repete é a ordem de prova, os
limites da plataforma e as armadilhas de C/C++ no ARM11.

## 1. Regra de camadas

- Código upstream/decomp fica quieto; o port mora num diretório próprio (`ports/zeebo` etc.).
- Camada de plataforma (shims BREW/GL/IFile/HID/áudio) é separada do código do jogo; o que for
  mecânico é gerado por script, não editado à mão em massa.
- Leia `AGENTS.md`/status do projeto antes de editar; commits/push só com pedido. Confira o
  branch e remotes (`origin` pode ser fork, `upstream` pode diferir).
- Estado atual de cada port não pertence a esta skill: ele vive no repo do port. Isto aqui é o
  padrão que se aplica aos ports.

## 2. Linha de montagem por marcos (não pule a ordem)

### M0 — o applet mínimo antes de linkar o jogo

Um applet próprio que prova:

- `.mod`/`.mif` com ClassID coerente, `AEEMod_Load` no início, sem VFP/coprocessador;
- `EVT_APP_START`, superfície visível (framebuffer ou GL), timer de um disparo, log serial
  (DBGPRINTF) e retorno ao AEE;
- `EVT_KEY` sintético via `--key-names` e, quando o projeto depender de pad, uma sonda IHID
  separada. Teclado sintético **não** prova IHID físico.

Sem M0 funcionando, qualquer bug de jogo fica indistinguível de bug de empacotamento.

### M1 — sonda de assets

- Abra **cada** arquivo do módulo via `IFileMgr`: `GetInfo` (tamanho), `OpenFile(_OFM_READ)`,
  `Seek`/`Read` em amostras no início/meio/fim, `Release` de todo handle.
- Se houver cache/paginação: teste unitário no host (hits, eviction, leitura cruzando página,
  última página parcial, fora de limites sem Seek/Read, short-read/seek error, release) **e**
  uma execução M1 no zeebx. Isso valida o algoritmo e a file API HLE; **não** prova integração
  com o core, hit rate de workload real nem armazenamento físico.
- PAK/arquivo comprimido: valide o leitor específico (não assuma que o arquivo solto provou o
  PAK). Confirme o encadeamento `PAK/IFile → buffer persistente → MMD_BUFFER → IMedia` quando
  o áudio vier de PAK.
- Guarde hashes/tamanhos de referência; compare por script, não por leitura ocular de log.

### M0/M1 de áudio

Antes de plugar o mixer do jogo, prove o caminho de áudio com dados conhecidos (PCM, IMA
ADPCM, MIDI) usando o SDK oficial:

- leia via IFile para buffer próprio; `IMEDIA_SetMediaData` com `MMD_BUFFER`; `Play`; mantenha
  o buffer vivo até Stop/Release;
- capture com `--dump-audio` e compare forma de onda/energia no host; `Play` retornando sucesso
  **não** prova decodificação;
- para concorrência, capture cada fonte isolada e juntas com mesma duração/entrada, alinhe e
  compare o resíduo; RMS agregado ou dois `Play` bem-sucedidos não provam que ambas contribuem;
- `MM_STATUS_DONE` com `nCmd == MM_CMD_PLAY` é fim; `MM_CMD_SETMEDIAPARM` (volume/pan) também
  pode emitir DONE e **não** é fim. Incremente geração antes de Stop/preempção e ignore DONE/ABORT
  atrasados; libere o clipe pelo timer/caminho do applet, não dentro do callback de mídia;
- `MMD_FILE_NAME` pode retornar sucesso e tocar silêncio dependendo da classe/path; se MP3 por
  arquivo estiver mudo em HLE, teste `AEECLSID_MEDIAMP3` com `MMD_BUFFER` lido via IFile.

### Integração do jogo

- Compile o jogo em ARM1136 soft-float; gate de VFP zerado no `.elf` (`novfp`/objdump);
- main do jogo em coroutine/fiber se ele bloqueia; todas as chamadas BREW/GL/EGL na pilha do
  applet depois do yield, nunca na pilha da coroutine;
- heap: o `.mod` mora dentro dos 32 MiB; audite `sizeof` dos structs no ABI alvo antes de somar
  vetores no papel (um `poly_list[32768]` de struct genérico pode custar 7,66 MiB; um
  `runtime::LIMIT=0x200000` pode custar 2 MiB; `romset` não comprimido passa de 100 MiB);
- ROMs grandes: paginação por `IFile` (páginas de 4 KiB com LRU) em vez de vetor residente;
  cada placa/layout precisa do seu adaptador e de prova byte a byte das regiões (chip CRC não
  valida stride/gaps/fill);
- tabelas de tamanho fixo do port (texturas, listas) estouram em silêncio; logue quando encher
  e libere objetos em `kmFreeTexture`/equivalente;
- se dois objetos definem o mesmo símbolo (ex.: estado de matriz), o linker escolhe um por
  weak/strong e o 3D quebra sem erro; verifique com `arm-none-eabi-nm` (T vs W) e unifique o
  estado na camada de plataforma;
- um hash de quadro igual entre builds pode significar “o caminho não foi exercitado”, não que
  a correção está certa; compare dois pontos e a condição de entrada dos dois testes.

## 3. Flags e runtime C/C++ no ARM11

Receita geral (adapte ao projeto):

```
arm-none-eabi-g++ -std=c++20 -Os -march=armv6 -mcpu=arm1136j-s -mfloat-abi=soft \
  -mno-thumb-interwork -fno-exceptions -fno-rtti -fno-unwind-tables \
  -fno-asynchronous-unwind-tables -fno-threadsafe-statics -ffp-contract=off \
  -ffunction-sections -fdata-sections -fno-builtin
```

- `-nostdinc`/`-ffreestanding` para não puxar libc; C++ grande costuma precisar de `libm.a`
  (floor/pow/sqrt) e de um pedaço mínimo de `libstdc++_nano.a` (ex.: `tree.o` para `multimap`).
  Linkar a libstdc++ inteira puxa `random.o`/`getentropy` e coisas que não existem no BREW.
- Trick do `INT32`: `newlib` do ARM define `int32_t` como `long`; se o upstream assume `int`
  (ex.: MAME/Model 2), force `-U__INT32_TYPE__ -D__INT32_TYPE__=int` (e tipos relacionados) de
  forma consistente em todos os TUs.
- `throw X` em código de terceiro: transforme mecanicamente por script em `zthrow = X` (força
  include de `zport.h` que aborta com mensagem) ou remova iostream/getenv/chrono; não edite o
  upstream à mão.
- Forneça `zlibc.c` (mem*/str*, wrappers de `MALLOC`, `vsnprintf` mínimo, `__errno`),
  `zcxx.cpp` (`operator new/delete` inclusive nothrow, `__cxa_*`, `std::__throw_*`).
- `AEEModGen` de vendor pode não executar `__init_array`; chame os construtores no
  `EVT_APP_START` (ou no topo do `AEEMod_Load`, **depois** de setar
  `g_pvtAEEStdLibEntry`).
- `__attribute__((noreturn))`/`[[clang::musttail]]`: GCC do ARM ignora `musttail` com aviso;
  em recomp com tail calls gerados, inspecione `arm-none-eabi-objdump -dr -C` e só aceite
  transferências irmãs com restauração de LR/SP; qualquer outro `BLX` indireto pode crescer a
  pilha. Verifique cada objeto, não só uma função.
- Cálculo de ponto flutuante: `-ffp-contract=off` evita fusão que muda resultado; não use VFP
  se o objetivo é ARM1136 soft-float; `gl` fixed-point (`GL_FIXED`) usa `<<16`.
- Em coroutine, `zhost_call`/trampolim troca para a pilha do host (ex.: `sp - 512`) antes de
  chamar helper BREW; nunca chame BREW na pilha do jogo. A pilha do jogo medida em um port
  (Daytona) foi ~8 KB; medir de novo é barato e evita estouro.

## 4. Lições específicas que se generalizam

### Sonic Adventure 1/2 (decomp Dreamcast → ARM)

- Separar o **applet** (plataforma) do **jogo** (`game.mk`/overlays) reduz o ciclo de build;
  use overlays `.ovl` para código SH-4 grande em vez de tentar tudo residente.
- Gates que pegaram regressão real: `integração` sem símbolos indefinidos/duplicados, zero VFP,
  zero trap de função, `host-selftest`, `hash_ref` com carimbo de build (build errado invalida
  a referência), e `strings` sem caminho pessoal de build (`-ffile-prefix-map`).
- `hash_ref` cobre desenho, não toda a lógica; um frame igual não prova comportamento.
- Stats de foco do SH-4/asm para ARM: traduza por script (ex.: `asm2c.py`) e valide cada corpo
  no oráculo; não confie em “parece equivalente”.
- Culling/correção de desenho: extensões GL anunciadas não provam desempenho; tempo em chamada
  GL mede submissão/espera de CPU, não GPU; `GL_RENDERER` não prova o SoC.
- Corrigir a causa no código compartilhado, não um sintoma por cena; e verifique se a mudança
  vale também para o outro jogo (SA1/SA2 compartilham camada de plataforma).

### Sonic Mania / RSDKv5

- Base 3DS com RenderDevice software e mixer `s16`; substituir só a saída (`FlipScreen` e
  AudioDevice), preservando o mixer, é menos arriscado que trocar a engine.
- O loop `RSDK_main` é bloqueante: coroutine de 256–512 KB; GL/EGL só na pilha do applet.
- Present por textura RGB565 `glTexSubImage2D` (UNPACK_ALIGNMENT 1) e arrays `GL_FIXED`; use
  entry points fixed (`glTexParameterx`, `glTexEnvi`) — os `i` não são seguros ali.
- `InitCache(ENABLE_STATIC_CACHE)` estourou com Plus; `RETRO_REVISION=2` reduziu bss de ~20,7
  para ~8,7 MB; orçamento de storage é por dataset (STG/TMP), não global; `AllocateStorage`
  retornando NULL é silencioso.
- `Data.rsdk` de 208 MB: mapear FS com hard link (zeebx rejeita symlink); prefixo `/3ds/...`
  removido no `_open`.

### Daytona USA (Model 2 → ARM)

- Geração AOT em C++ offline em vez de JIT SLJIT no console (ARMv6 sem páginas executáveis
  dinâmicas); divida por complexidade de função gerada, não por “número de shards” de outro
  jogo.
- Auditoria de memória no ABI alvo é obrigatória: compile `sizeof` com o compilador ARM e leia
  `.rodata`; structs genéricos do MAME (polígonos, tabelas de recomp, SCSP) dominam os 32 MiB
  mais do que o jogo em si.
- Paging de ROM: cache de 4 KiB com LRU, CRC por chip, preencher somente bytes das lanes
  corretas — nunca sobrescrever chips vizinhos com zero; compare regiões completas byte a byte.
- Model 2 Original ≠ Model 2A-CRX: periféricos, MAME drivers e som mudam; reutilize só as
  camadas de plataforma/GLES/som genéricas.
- Modelo de execução: um frame por tick do ISHELL timer, na stack `.bss`; toda chamada BREW a
  partir da stack do jogo passa por `zhost_call` (troca de SP).

### CvS2 / port oficial

- Escolha do SDK é do projeto (ex.: SDK oficial BREW/Zeebo em vez de ZSDK); não substitua
  silenciosamente a toolchain.
- M0/M1 de áudio como acima; cada jogo define seus próprios formatos e tabela de sons.

### SH-4 asm à mão (CNK) — lições

Os caminhos desta seção são do checkout do port SA2/CNK (`sdk/ninja/`, `pending/`, `tests/sh4/`),
não deste repositório.

- Decodifique o asm em `sdk/ninja/X.c` à mão: `FTRV` é column-major
  (`m0*a+m4*b+m8*c+m12*w`), `FIPR` escreve em `FR[n+3]`, par de `FMOV` tem o registrador par no
  endereço menor. Escreva C em `pending/`, adicione **um** caso ao oráculo
  (`tests/sh4/oracle.py CASE`), rode um caso por vez e **mute o kernel** (inverta um compare)
  para provar que o caso pode falhar.
- Meça instruções ARM **dinâmicas**, não contagem estática de `bl` (ex.: qemu-system-arm com
  `-accel tcg,one-insn-per-tb=on -d exec`, contando linhas `^Trace`; compare 16 vs 80 vértices;
  custo por operação em `armop.sh`). Teste o wiring só numa cópia scratch; não na árvore viva.
- O soft-float do `libgcc` já é apertado no ARM1136: `fmul` 39 instruções, `fadd` 55, `fdiv`
  126. Produto escalar fundido em inteiro pode custar **mais** (dot3 290 vs cadeia 227); só
  cadeias repetidas ganham (d^17 em fixed-point 94 vs 160; Newton 1/z ~70 vs 126). Os kernels
  de vértice já chegam perto do mínimo (ganhos de 4–13%); o emissor de strip (Texture) ganhou
  ~45% removendo subs redundantes, usando compares inteiros de produtos e escala UV inteira
  para `uvscale` potência de dois.
- `CNK_FLAGS(head) = (head>>8)&0xff`: um teste com `flags<<8|0x1234` está errado (0x12 vaza);
  use `flags<<8|0x34`.
- O SH-4 faz flush de denormais: faça `ftz` nos dois lados do oráculo ou `dot^17` com
  underflow gera diferença falsa. Somas que se cancelam não têm ULPs com significado: o
  oráculo aceita cabeçalho `* tag: f_name ulps=N abs=X`.

## 5. Input e apresentação

- O caminho do pad comercial é `IHID`/`IHIDDevice`/`ISignal`; o jogo normalmente abre o IHID
  por conta própria. Homebrew não alimenta IHID de jogo comercial.
- `EVT_KEY` é teclado BREW/AVK; não confunda com pad. No Zeebo, HOME é `AVK_CLR` no teclado e
  botão HID próprio no pad; o `start` do pad chega como `AVK_ZB_CONFIRM 0xe064` e não como
  `AVK_SELECT` (o helper oficial marca Start e cliques de stick como indisponíveis).
- Detecção de gamepad e suspend/resume são obrigatórios em jogo Zeebo: trate
  `OnGamepadConnected/Disconnected`/hot-plug e recrie recursos no resume.
- O jogo pode ter convenção de nomes de botões própria; o mapa de UIDs do `hid_devices.cfg`
  é a fonte. Veja `hid-controllers.md`.
- Apresentação 3D: o guest pode usar GLES 1.1 fixed-point; no zeebx o rasterizador software
  reproduz; no console real a GPU é Adreno 130. Valide no mínimo no zeebx e depois no hardware
  para o que depender de GPU/performance.

## 6. Diagnóstico e evidência

- **Bissecção por chamadas** para crash sem símbolos: compile com `-finstrument-functions`,
  grave um ring buffer das últimas N entradas em arquivo de log, leia um contador de parada
  (`ringn.txt`) e binseccione a contagem; cada execução leva segundos. É mais confiável que
  adivinhar pelo endereço de `pc` (que pode ser início de bloco).
- **Frames**: capture com `--dump-gl=DIR`/`--shots`/`--dump`; monte contact sheets com PIL (grade
  com rótulos) e use visão; antes, calcule brilho médio para achar frames pretos/piscando.
  Sempre compare dois momentos (menu e gameplay) e um log de evento; “um screenshot bonito” não
  prova jogabilidade.
- **Memória**: logue `malloc`/heap e pico de stack em pontos; no zeebx alguns relatórios
  excluem módulo/superfícies do heap e podem reportar total/largest como 0 — leia o código do
  relatório e a fonte real (`.mod` dentro do heap) antes de concluir folga.
- **Áudio**: capture WAV e compare com decodificação no host; verifique duração/loop/energia;
  não julgue por “ouvi falar”.
- **Logs**: cuidado com quota por categoria; linhas idênticas podem ser colapsadas `(Nx)` e
  perder ordem — ponha número de sequência no valor quando a ordem importar; logue em potências
  de 2 para contadores.
- **Tempo**: separa tempo lógico (ticks/frames), tempo de parede e número de instruções. Um
  port mais rápido em tempo de parede pode estar fazendo menos trabalho; compare work + output.

## 7. Limites que não mudam

- Heap 32 MiB com `.mod` dentro; stack padrão 32 KiB; save ≤64 KiB; NAND 1 GB compartilhada.
- O guia desencoraja stdlib e variáveis estáticas globais em módulos dinâmicos; o
  `elf2mod` pode tolerar algumas, mas o emulador não impõe nada disso. Trate como **não
  verificado no hardware** o que só rodou no zeebx.
- Sem GPU do host no core Libretro; sem libc; sem threads no BREW; sem rede viva da loja.
- “Rodou no zeebx” ≠ “roda no Zeebo”; “compilou” ≠ “funciona”; “passou no hash” ≠ “o caminho
  foi exercitado”.

## Relacionados

- [Plataforma](platform.md) — heap, stack, NAND e APIs que definem os limites.
- [Toolchain](toolchain-mod.md) — flags, `.mod`/`.mif` e diagnóstico de build.
- [Áudio, vídeo e assets](audio-video-assets.md) — codecs, GLES e otimização de assets.
- [Controles HID](hid-controllers.md) — input físico e emulado.
- [Evidência e proveniência](testing-provenance.md) — o que conta como prova e como registrar.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 — memória, áudio, IHID e boas práticas.
[^port-measurements]: Logs de build/teste e medições dos ports SA1, SA2, RSDK, Daytona e CvS2 (2026).
[^zeebo-wiki]: requeijaum/zeebo-wiki.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — arquitetura HLE e ferramentas de execução.
