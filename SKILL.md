---
name: zeebo-dev
description: Use when working on Zeebo/BREW emulation, ports, or RE.
version: 0.2.0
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

Esta skill condensa o modo de trabalhar em projetos do Zeebo: emulação, engenharia reversa,
toolchain BREW, ports nativos, áudio/vídeo, controles USB e disciplina de teste. Ela é ao
mesmo tempo uma skill de agente (leia este arquivo e abra `references/` sob demanda) e um
bundle OKF v0.3 navegável (`index.md` → conceitos em `references/`). A documentação é em
português; responda no idioma do usuário e use os termos técnicos em inglês quando eles forem
o nome real da coisa. Ela não substitui o código nem o estado atual dos repositórios de
projeto.

Fontes primárias vivem nos próprios repositórios (`AGENTS.md`, `ARCHITECTURE.md`, `docs/`).
Estado de projeto, branches e contagens de testes envelhecem: **verifique no checkout atual**
antes de citar. As referências desta skill explicam o porquê e os erros caros; não substituem a
leitura do código.

## When to Use

- Use ao mexer em `zeebx-emu`/`zeebx-core`, emuladores HLE ou LLE do Zeebo, `.mod`/`.mif`,
  toolchain BREW, ports de jogos/decomps, áudio/vídeo/assets, controles USB HID, RE de
  firmware/ABI ou docs/PRs do ecossistema.
- Use quando um colega novo pergunta “por onde começo”, “isso roda no hardware?”, “como compilo
  um `.mod`?” ou “como testo áudio/input?”.
- Não use para consoles fora do Zeebo/BREW (PS1, PS2, Saturn, Dreamcast nativos) ou para uma
  tarefa genérica de Rust/C++ sem relação com BREW — carregue a skill do projeto ou da
  plataforma adequada.

## Prerequisites

- Acesso ao checkout do projeto alvo e seus docs (`AGENTS.md`, `ARCHITECTURE.md`, `docs/`);
  leia o estado atual antes de citar.
- Ferramentas conforme a tarefa: `git`, `gh`, toolchain ARM (`arm-none-eabi-*`) e/ou Rust;
  Qt 6.4+ para o frontend Qt; Wine para `elf2mod.exe`/`cifc.exe`; Ghidra 12.1 + JDK 21 para RE;
  Python 3 + PyYAML para validar este bundle OKF (`scripts/okf_lint.py`).
- Nada de ROM, firmware, segredo ou chave pessoal no diff; builds pesados vão no disco de
  trabalho designado, com RAM/swap medidos (`free -m`) e jobs limitados.

## How to Run

- Para usar como skill: instale o repo em `~/.claude/skills/zeebo-dev` ou
  `~/.hermes/skills/project-specific/zeebo-dev` (ver `README.md`); o Claude Code/Hermes lê
  `SKILL.md` e abre `references/` sob demanda.
- Para navegar como wiki: leia `index.md` (catálogo com descrições) e depois o conceito em
  `references/` relevante; cada conceito é um documento OKF v0.3 com `type`, `tags`, `sources`
  e links cruzados.
- Antes de propor edição: `git status --short`, `git branch -vv`, `git remote -v`; depois rode o
  gate de validação `python3 scripts/okf_lint.py`.
- O estado real vive no checkout do projeto alvo, não nesta skill. Aqui é conhecimento
  compilado e método; atualize quando aprender algo durável (ver `AGENTS.md`).

## Quick Reference

| Preciso de... | Leia |
|---|---|
| fatos de hardware, BREW, memória, formatos | [references/platform.md](references/platform.md) |
| HLE vs LLE, arquitetura Zeebx, determinismo | [references/emulators.md](references/emulators.md) |
| compilar/reverter `.mod`, `.mif`, SDKs, Ghidra | [references/toolchain-mod.md](references/toolchain-mod.md) |
| port nativo/decomp, M0/M1, coroutines, memória | [references/native-ports.md](references/native-ports.md) |
| áudio, vídeo, GLES/ATITC, otimizar assets | [references/audio-video-assets.md](references/audio-video-assets.md) |
| IHID, `hid_devices.cfg`, Dragon/Z-Pad/Boomerang | [references/hid-controllers.md](references/hid-controllers.md) |
| vtables, ROMFS/XIP, LLE, Z-Wheel, wiki | [references/reverse-engineering.md](references/reverse-engineering.md) |
| evidência, testes, licenças, Git/PR | [references/testing-provenance.md](references/testing-provenance.md) |
| índice navegável/OKF | [index.md](index.md) e [references/index.md](references/index.md) |

Os comandos de shell desta skill são exemplos; execute via `terminal` depois de adaptar
caminhos e branch ao checkout alvo. Ferramentas nativas do Hermes devem ser chamadas pelo
nome (`read_file`, `search_files`, `terminal`, `patch` etc.), não por utilitários equivalentes.

## Procedure

### Regras que não se negociam

1. **Proveniência e licença primeiro.** Zeebx é GPL-2.0-or-later; Zeebulator é GPLv3; Zeemu é
   GPL-3.0; curupira é MIT; ZSDK não tem arquivo de licença. Estudar outro projeto para aprender
   comportamento é permitido; copiar código entre licenças incompatíveis ou de projeto sem
   licença, não. Reimplemente a partir da API/observação e registre de onde veio cada fato.
   Binários OEM, firmware, ROMs, dumps e assets de jogos ficam fora do git.
2. **Afirmação vem com medida.** “Compila”, “abre” e “retorna sucesso” não provam render,
   áudio, física nem jogabilidade. Prove com pixels, WAV, log, hash de quadro ou memória. Se
   não mediu, escreva “não medido” — não arredonde para uma impressão.
3. **HLE não é hardware.** Rodar no emulador prova a camada BREW implementada e o caminho de
   teste, não o heap, o QDSP-5, a GPU Adreno 130, o IHID físico nem a NAND do console. Valide
   no hardware o que a afirmação precisa de hardware; até lá chame de HLE.
4. **Escopo e Git.** Não commite, faça push nem abra PR sem pedido explícito. Trabalhe numa
   branch/worktree própria; deixe o checkout principal do usuário intacto. Confira
   `git status`, `git remote -v` e a branch base antes de editar.
5. **Recursos são parte do teste.** Heap BREW é **32 MiB, com o `.mod` já carregado dentro
   dele** (o guia oficial diz isso; jogos individuais podem ter folga diferente e isso não se
   extrapola). Stack padrão 32 KiB; save do jogo fica em `/mod/<app>/udata/` e o limite
   documentado é 64 KiB. Builds pesados e capturas vão no disco de trabalho designado, não no
   `/` quase cheio nem em `/tmp`; em máquina com pouca RAM use `CARGO_BUILD_JOBS=1` e meça
   `free -m` antes de builds grandes.

### A plataforma em uma tela

| Item | Fato |
|---|---|
| SoC | Qualcomm **MSM7201A**: ARM11 **ARM1136** (ARMv6, 528 MHz, soft-float/VFP só se o binário usar) + QDSP-5 + ARM9 de modem |
| GPU | **Adreno 130**, OpenGL ES 1.0+ Common Profile exposto via extensão BREW (`EGL` sobre `IDisplay`/`IBitmap`) |
| Memória | 128 MB DDR + 32 MB empilhado; NAND 1 GB; BREW heap 32 MiB |
| Vídeo | framebuffer **640×480 RGB565**, 4:3, saída composta PAL-M/NTSC; `IDisplay`/`IBitmap`/`IGraphics` para 2D |
| Sistema | **Qualcomm BREW 4.0.2** customizado (Zeebo/TecToy), COM-like em C sobre AEE |
| Entrada | 2 controles USB **HID** via `IHID`/`IHIDDevice`/`ISignal`; não é teclado BREW |
| Áudio | MIDI/wavetable (72 vozes, 512 KiB, 44 kHz), MP3, PCM, IMA ADPCM, CMX, QCELP; 1 MIDI + até 4 `IMedia` codificados |
| App | `.mod` ARM relocável + `.mif` (metadados/recursos) + `.sig` (autorização); nome do diretório é o App ID |
| Execução | event-driven: `AEEMod_Load` → `AEEModGen`/`AEEAppGen`, `HandleEvent` (`EVT_APP_START`, `EVT_APP_SUSPEND/RESUME`, `EVT_KEY`, `EVT_USER`), timers e `AEECallback`; sem `main()` nem libc |

**HLE** reimplementa o runtime BREW no host: o binário ARM do jogo roda num core emulado e as
chamadas de vtable são interceptadas. **LLE** boota a firmware real (`1.1.2_APPS.bin` +
`1.1.2_AMSS.bin`) em Unicorn/ARM1136+ARM926. Os dois servem um ao outro: a firmware é ground
truth para comportamento de API, e o HLE é o caminho prático para rodar jogos.

O ponto central do HLE: interfaces BREW são structs com ponteiro para vtable. O emulador entrega
vtables em endereços-sentinela não mapeados; quando o guest executa `BLX`/`BL` para lá, o core
aborta o fetch, o endereço identifica `(interface, slot)`, os argumentos são lidos pela AAPCS
(`r0..r3`, depois pilha) e a implementação nativa responde. **A ordem dos slots é ABI.**

### Primeiro contato com um projeto

1. Leia `AGENTS.md`, `README.md`/`ARCHITECTURE.md` e o índice de `docs/` do repo. Em `zeebx`,
   comece por `ARCHITECTURE.md` e `docs/implementation/README.md`.
2. Rode `git status`, `git branch -vv`, `git remote -v`; identifique a branch de integração
   (`upstream/development` no zeebx, não `dev` do fork).
3. Localize a ferramenta de teste real: `zeebx` (Qt ou CLI/headless), `ZEEBX_GPU=0`,
   `--dump-gl`, `--dump-audio`, `--shots`, `--serial`, `--keys` — e leia o que cada uma cobre.
4. Escolha o menor experimento que falha ou passa de forma distinguível: M0/M1, sonda de
   áudio, teste unitário, frame hash.
5. Só depois mexa na camada visada. Regra da casa: prefira uma pergunta a um palpite bem
   escrito.

### Receitas

#### 1. Mexer no emulador HLE (`zeebx-emu`)

- Branch de integração oficial: `upstream/development` (`ZeebxTeam/zeebx-emu`); `origin` pode
  ser o fork do usuário e `origin/dev` não é o oficial. Crie worktree própria:
  `git worktree add -b <branch> <path> upstream/development`. `git worktree move` falha entre
  sistemas de arquivos; use `remove` + `add`.
- `zeebx-core` é repo irmão (`ZeebxTeam/zeebx-core`). Para desenvolver com mudança local do
  core, suba a versão local, use `[patch.crates-io]` apontando para o path **e** faça
  `cargo update -p zeebx-core`; sem casar o requisito o Cargo ignora o patch. Antes do PR,
  troque o patch por uma versão publicada.
- **Não compartilhe `CARGO_TARGET_DIR` entre worktrees sem cuidado.** O fingerprint é por
  worktree, mas o binário de saída tem o mesmo nome; o Cargo pode dizer `Finished` e rodar o
  binário do outro worktree. Use target dir próprio, ou `touch src/lib.rs` e confira o tempo
  de build e os nomes dos testes na saída.
- Builds de teste: `cargo test --release --locked -p zeebx --lib` (com `CARGO_BUILD_JOBS=1` em
  máquina apertada); Qt precisa de `qmake6`/Qt 6.4+. Se um teste falhar, confira se ele já
  falha num checkout pristine/base antes de chamar de regressão.
- `zeebx run`/`bench` rodam no `Machine` **sem passar pela `Session`**. Hook ligado na
  `Session` (patch, opções, por exemplo) só vale em `session`, Qt, libretro e headless; para
  smoke testar use `zeebx session <pkg> --seconds=N` e confirme também o caminho desligado.
- Determinismo: o quadro é reproduzível bit a bit **com o mesmo estado de cache de extração**.
  Três execuções com cache quente dão o mesmo número de instruções; a mesma ROM com cache
  recém-extraído pode deslocar `CreateInstance` e o heap. Aqueça o cache antes de comparar
  execuções, ou você mede o cache e não a mudança.
- Save state `.zbxstate` (`ZBXS`) guarda o `mem.module` inteiro e exige o mesmo `module.len()`
  ao restaurar. Restaurar um state antigo sobrescreve o código novo em RAM; valide correção
  de código em **boot limpo**, nunca restaurando state pré-fix.
- Antes de propor otimização, perfis e tempos: meça no instrumento certo. Custo de chamada de
  API não inclui só o corpo do método; o `halt`/reentrada do JIT precisa de micro-teste
  próprio. Tempo em chamada GL mede submissão/espera de CPU, não tempo exclusivo de GPU.

#### 2. Decompilar e reconstruir um `.mod` BREW

- `.mod` **não é ELF**: magic `BREW` em `+0x08`, código em `+0x40`/offset variável (ex.:
  `0x200` em módulo externo com stub de relocação), tabela de relocação embutida; primeiro
  código é `AEEMod_Load`. O produto vem de `arm-none-eabi-gcc` → `arm-none-eabi-ld` com
  `elf2mod.x` → `elf2mod.exe` sob Wine.
- Ghidra headless: importar raw como `ARM:LE:32:v6`, base **`0x10000`** (confirmada por
  entradas de função documentadas e padrão de instrução conhecido; endereços da doc do zeebx
  são endereço de memória). **Não** force função em endereço não provado.
- Sem símbolos, o binário carrega strings de assert/log com nomes de arquivo `.c` originais.
  Extraia strings com endereço, resolva os labels `s_..._<addr>` no C decompilado e agrupe por
  nome de arquivo; propague cobertura pelo grafo de chamadas.
- SDK: use os headers de **BREW 4.0.2 SP19** (a versão exata do Zeebo) e cuidado com SDK MP:
  ele puxa classes que o HLE não tem (ex.: `MemCache1 0x0106e415`) e o módulo morre com
  `returned 1`. Para `AEEModGen.c`, a versão do `zsdk-src/third_party/brew_crt` põe
  `AEEMod_Load` em `.text.AEEMod_Load`; a stock deixa `AEEMod_AddRef` no offset 0.
- Flags que funcionam: ARM mode, ARM1136J-S, soft-float, freestanding:
  `-Os -march=armv6 -mcpu=arm1136j-s -mfloat-abi=soft -mno-thumb-interwork -ffreestanding
  -nostdinc -fno-builtin -fno-common -ffunction-sections -fdata-sections -fno-unwind-tables
  -fno-asynchronous-unwind-tables '-D__declspec(x)='`; `-mno-thumb-interwork` e `--emit-relocs`;
  **não use `-fPIC`** (relocações GOT são rejeitadas pelo `elf2mod`). C++: `-fno-exceptions
  -fno-rtti -fno-threadsafe-statics`. Sem libc: shims próprios de `mem*`/`str*` e `__errno` se
  precisar de `libm`.
- **Armadilha do `.mif`:** `.mif` tem header de 0x20 bytes e tabela de offsets; applet 20 B,
  dependência 8 B `(clsid, 0)`, privilégios 4 B. Com `cifc.exe` (Toolset 7.10 sob Wine), a
  dependência que realmente vira registro é o bloco **top-level** `Dependencies { ... }`; o
  `deps = { ... }` dentro de `Applet` é silenciosamente ignorado. `0x0101414E` = acesso a
  `fs:/card0/`. O `.mif` precisa estar ao lado do `.mod` com o mesmo basename e o ClassID
  igual ao do `.bid`; confira o ClassID no `.mif` gerado.
- Para portar applet novo, `zeebx run X.mod` acha o ClassID pelo `.mif` irmão; sem ele, o erro
  é “no .mif next to the module...”. Teste em boot limpo; o save state antigo mascara mudança
  de código.
- Para applets completos (texto, banco SQLite, catálogo, ícones), veja os fatos de shell em
  `references/reverse-engineering.md`; não recrie a Z-Wheel/loja por engano: ela é o shell OEM
  (`tectoy.mod`, app 274755), não um controle.

#### 3. Port nativo de jogo / decomp para `.mod`

- Separe em camadas: código upstream intocado, diretório de port, shims de plataforma e o
  empacotamento. Não misture fonte do jogo com a camada BREW; derive por script o que for
  mecânico.
- **M0 (applet mínimo):** prove `.mod`/`.mif` + ClassID + `EVT_APP_START` + superfície visível
  + timer + log serial + `EVT_KEY` sintético. **M1 (assets):** abra cada arquivo do módulo via
  `IFileMgr`, confira `GetInfo`, `OpenFile`, `Seek`/`Read` em amostras e `Release`; uma tela
  PASS/FAIL e contagens no serial. **Áudio:** sonda separada com PCM/IMA ADPCM/MIDI conhecidos,
  capture WAV e compare forma de onda/energia; `Play` retornando sucesso **não** prova som.
- O applet é event-driven: sem loop infinito; timer redesenha e devolve o controle. Trate
  `EVT_APP_SUSPEND/RESUME` recriando timers/objetos e não confie em zero-fill inicial: inicialize
  todos os campos em `EVT_APP_START`.
- Se precisar de coroutine/fiber (engine com loop bloqueante), rode o loop numa pilha ARM
  própria e faça **todas** as chamadas BREW/GL/EGL na pilha do applet depois do yield, nunca na
  pilha da coroutine.
- Memória: o `.mod` já mora dentro do heap de 32 MiB; faça auditoria de `sizeof` dos structs
  grandes no ABI alvo (armv6 soft-float) antes de somar vetores no papel. ROMs grandes vão
  para paginação via `IFile` (cache de páginas), não para RAM residente; valide com M1 e
  comparação byte a byte das regiões.
- Nada de libc do host no link final: se um header do upstream pedir `stdio.h`, use include de
  headers só para compilar e deixe o link acusar dependências acidentais. `AEEModGen` da
  vendor pode **não** rodar `__init_array`; chame os construtores no `EVT_APP_START` ou use um
  CRT que faça isso.
- Áudio do alvo manda: rastreie a tabela de sons do próprio jogo antes de escolher codec.
  Formatos de um port não se generalizam para outro. Respeite o limite de 1 MIDI + 4 `IMedia`
  codificados no guia; em `zeebx` muitos caminhos HLE funcionam sem ser o caminho do hardware.
- Escreva português/inglês conforme o repo; mensagem de commit é frase declarativa, sem
  conventional-commit no histórico recente do zeebx. Antes de “pronto”, rode os gates do
  projeto e anexe as evidências reais.

#### 4. Controles HID (host e guest)

- O guest vê `IHID::GetDeviceInfo`: `{nDeviceType, wProductID, wVendorID, bBluetoothDevice}`.
  Os dois controles oficiais têm o mesmo tipo `0x0106c3fd` (joystick), mesmos UIDs de botões e
  eixos; a diferença é VID/PID: **Dragon `1EAA:0135`**, **Z-Pad `1A5C:3033`**, Boomerang
  `15A2:0003`. O guest não recebe descritor HID cru; distingue por VID/PID.
- `hid_devices.cfg` da firmware mapeia `VID:0x..:PID:0x..`, 12 `BUTTON:n:UID`, `AXIS:...`,
  `RUMBLE:...`; não tem linha de hat nem comando de init. Não substitua o arquivo inteiro:
  preserve as entradas dos controles oficiais.
- No host Linux, capte o dispositivo exato: `lsusb`, sysfs do HID, `usbhid-dump` e depois
  `/dev/input/eventN` (evdev já é decodificado pelo kernel, não é relatório USB cru). Em
  64-bit, `input_event` tem valor `i32` com sinal: `struct.Struct("@llHHi")`.
- Dragon físico no Linux expõe botões `BTN_JOYSTICK..BTN_BASE6` (288–299), stick direito em
  `ABS_Z/ABS_RZ`, D-pad em `ABS_HAT0X/Y`; gilrs não tem mapping embutido. O Zeebx registra o
  mapping SDL antes do `GilrsBuilder::build()` e imprime VID:PID/fonte do mapping em
  `zeebx controls`. Detalhes e mapa completo em `references/hid-controllers.md`.
- Boomerang real exige **relatório de ativação** de 8 bytes no hidraw (Report ID 0 +
  `00 78 00 03 00 00 00`); sem isso o acelerômetro fica estático. `written: 7` no hidraw pode
  ser enganoso (Report ID errado). Leia o quirk no reference antes de mexer.
- No guest, jogo comercial abre o IHID por conta própria; homebrew não injeta input nele.
  `GetConnectedDevices` com tipo 0 pode retornar 0 no zeebx; enumere pelo UID do joystick.
  `GetNextButtonEvent` vazio: zeebx responde `EFAILED`, header diz `AEE_ENOMORE (47)` — trate
  os dois como “acabou”.
- Não auto-selecione receptor/controle real em silêncio; a escolha do usuário manda, e um
  receptor com permissão negada ainda precisa aparecer para o aviso/desbloqueio.

#### 5. LLE, firmware e engenharia reversa

- Antes de escrever shim HLE para “classe ausente”, verifique o ROMFS/XIP embutido em
  `1.1.2_APPS.bin`: `forms.mod`, `widgets.mod`, `isql.mod`, `qcsans_ttf.mod`, `icontrols.mod`,
  `imenu.mod`, `framewidget.mod`, `tectoy.ttf`, `aeecontrols.bar` podem estar lá. A ordem de
  `CreateInstance` deve ser a do shell: núcleo próprio → módulos ROM em ordem → stub só para
  o que nenhum módulo implementou.
- **Lei da vtable medida:** `vtable index = SDK row + 2` para `IShell`/`IDisplay` do título;
  **exceção medida**: chamadores de widget/forms/btfe indexam `IDisplay` como SDK row + 1.
  Não confie no índice sem logar `(família, slot, LR)` e olhar a forma dos argumentos.
- `CreateInstance`: limpe `*ppObj = 0` antes de sondar, use ponteiro scratch **por profundidade
  de chamada** e trate `rc == 0 && obj == NULL` como falha (construtor OEM pode ser
  dependente de tempo; retry é legítimo). `QueryInterface` ou devolve objeto válido + 0, ou
  `NULL` + `ECLASSNOTSUPPORT (3)`.
- AAPCS: `this` é `r0`; um método de 4 argumentos passa o 4º em `r3`, não em `[sp]`. Confira
  a aridade no header antes de ler pilha.
- Firmware é ground truth: endereços, strings e construtores são evidência; numere
  `[CONF]` com endereço/arquivo. Não misture fatos da firmware com suposições de stack/SDR.
- Ao publicar no `zeebo-wiki`, siga os gates e o estilo do repo (página em inglês, uma
  sentença por linha, prosa curta, `Evidence:` por seção, `GROUPS` para a página aparecer,
  deploy verificado por `gh run` + URL). Regras práticas em `references/reverse-engineering.md`.

#### 6. Documentação e PRs

- Docs de implementação têm números e unidades; não copie frase de PR antigo sem conferir no
  diff/base atual. Toda mudança de API/comportamento vem com doc correspondente e teste.
- PR body: o que mudou, como mediu, o que **não** foi validado e follow-ups. Revise o body
  contra o diff antes de pedir revisão. Em repositórios com CI `workflow_dispatch`, “sem checks”
  não é falha.
- Obedeça ao AGENTS.md do repo: nomes de binário, par `.so`/`.info` do libretro, chave de
  atualização, `THIRD-PARTY-NOTICES`, `Cargo.lock --locked` e feature flags (`desktop`/`gl`/
  `audio`/`soundfont`). O core Libretro não linka biblioteca de host.

## Pitfalls

- **Achar que `.mod` é ELF** ou que `elf2mod` aceita qualquer ELF: primeiro símbolo `.text`
  tem que ser `AEEMod_Load`; sem `--emit-relocs`/script oficial não funciona.
- **Usar SDK MP/BREW MP por engano** em applet do Zeebo: pede classes que o HLE não tem.
- **`-fPIC`**, VFP, exceções C++ ou `libc` no link de `.mod` → relocações/instruções rejeitadas
  ou trap em runtime.
- **Ordem de slots de vtable** errada: um deslocamento “+1” lê lixo silenciosamente; confirme
  por aridade/argumentos e contra firmware/headers.
- **Heap de 32 MiB com o módulo dentro**: structs de recomp (poly lists, caches, tabelas)
  somam dezenas de MiB e o `malloc` falha silenciosamente; meça `sizeof` no alvo e pagine.
- **Migrar código entre GPL/MIT/sem licença** ou commitar ROM/assets OEM: bloqueia release e
  contamina o repo; clean-room sempre.
- **Confiar em save state para validar rebuild** ou em cache frio para comparar determinismo:
  os dois mascaram a mudança.
- **`Play`/`SetMediaData` retornando sucesso** sem captura de áudio; `MM_STATUS_DONE` com
  `nCmd == MM_CMD_PLAYSETMEDIAPARM` não é fim de playback — filtre por `MM_CMD_PLAY` e por
  geração.
- **Contagem de mensagens de status**: `GetNextButtonEvent` vazio é `EFAILED` no HLE e
  `AEE_ENOMORE` no header; `GetConnectedDevices(0)` pode ser 0.
- **Auto-detectar modelo físico pelo VID/PID sem captura**: Dragon host está medido; Z-Pad
  físico `1a5c:3033` só está na tabela — confirme antes de afirmar que o host distingue.
- **Build em `/` ou `/tmp` cheios** e dois builds Rust concorrentes em máquina de pouca RAM:
  corrompe artefatos ou mata o processo por OOM. Use o disco de trabalho e jobs limitados.
- **Achar que a Z-Wheel é o volante**: Z-Wheel é o shell/loja OEM (`tectoy.mod`, app 274755),
  o volante é outro applet/periférico. Não confunda os dois em RE.
- **Documentar “não medido” como fato**: o próximo agente acredita. Mantenha a lista de
  lacunas explícita.

## Verification

Checklist de entrega:

- [ ] Branch/worktree própria; `git status` limpo antes e depois; nenhum ROM/firmware/credencial
      no diff.
- [ ] Comando de build/teste realmente rodado; saída conferida (tempo/contagem/filtro de teste,
      não só `exit 0`).
- [ ] Evidência proporcional: teste unitário, frame/screenshot ou hash, WAV/medida de áudio,
      log de serial, ou medida de memória; quando for HLE, rotulado como HLE.
- [ ] Não medido listado (Z-Pad físico, hardware, backend Windows/macOS, dois controles…).
- [ ] Docs/AGENTS/notas do repo atualizados; PR body reconciliado com o diff.
- [ ] `python3 scripts/okf_lint.py` retorna `errors: 0`; se editou conceito, atualizou
      `generated.at`, `sources`, links, `index.md`/`references/index.md` e `log.md`.
- [ ] Nada de segredo, token, chave pessoal ou caminho de máquina em arquivo público.

## References

Leia sob demanda; cada arquivo é também um conceito OKF com links para os vizinhos:

| Arquivo | Assunto |
|---|---|
| `references/platform.md` | Hardware, BREW 4.0.2, ABI/vtables, memória, `.mod`/`.mif`/`.sig`/`.bar`, formatos |
| `references/emulators.md` | HLE vs LLE, projeto Zeebx, arquitetura, backends de CPU, determinismo e save states |
| `references/toolchain-mod.md` | Toolchain ARM/BREW, elf2mod/cifc, SDKs, Ghidra, compilar e empacotar `.mod` |
| `references/native-ports.md` | Fluxo de port nativo, M0/M1, coroutine, memória, lições de SA1/SA2/RSDK/Daytona/CvS2 |
| `references/audio-video-assets.md` | Codecs e `IMedia`, MIDI, vídeo, GLES/ATITC, otimização de assets |
| `references/hid-controllers.md` | IHID, `hid_devices.cfg`, Dragon/Z-Pad/Boomerang, evdev/SDL, quirk de ativação |
| `references/reverse-engineering.md` | Ghidra, strings, vtables, ROMFS/XIP, LLE, `zeebo-wiki` |
| `references/testing-provenance.md` | Disciplina de evidência, tipos de teste, determinismo, licenças, Git/PR |

Índice navegável: [index.md](index.md); manutenção do wiki/OKF: [AGENTS.md](AGENTS.md);
histórico: [log.md](log.md).
