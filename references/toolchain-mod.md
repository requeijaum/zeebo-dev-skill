---
type: Reference
title: Toolchain — do C/C++ ao .mod e do .mod ao C
description: "SDKs BREW, receita de compilação/empacotamento .mod, .mif, ZSDK, elf2mod/cifc e Ghidra."
tags: [zeebo, brew, toolchain, elf2mod, mif, zsdk, ghidra]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: brew-sdk-toolset
    resource: "scope: BREW 4.0.2 SP19 SDK headers and Toolset 7.10 elf2mod/cifc"
    title: "BREW 4.0.2 SP19 SDK and Toolset"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator and CLI behavior"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
---

# Toolchain: do C/C++ ao `.mod`, do `.mod` ao C

A receita vem do SDK/Toolset[^brew-sdk-toolset]; o comportamento do `zeebx` e as regras de wiki abaixo vêm do repositório[^zeebx-emu] e da wiki[^zeebo-wiki].

## 1. O que existe para compilar

O Zeebo usa **BREW 4.0.2** (service pack 19 é a referência usada pelos projetos). Há três
famílias de SDK/CRT que aparecem na prática:

| Peça | Uso |
|---|---|
| Headers BREW 4.0.2 SP19 | Fonte canônica das vtables/classes; use-os para código de applet |
| `elf2mod.x` + `elf2mod.exe` (Toolset) | Linker script + empacotador `.mod`; `elf2mod.exe` roda sob Wine |
| `cifc.exe` (Toolset 7.10) | Compila `.cif` → `.mif` (e descompila `.mif` → `.cif`) |
| `AEEModGen.c` / `AEEAppGen.c` | Contrato do AEE (`AEEMod_Load`, `IModule`, `AEEApplet`) |
| `zsdk-src` | PAL C++14 sobre BREW, com CRT próprio (`brew_crt`), scripts e headers; não é o SDK oficial |
| `zsdk-src/third_party/brew_crt/AEEModGen.c` | Coloca `AEEMod_Load` em `.text.AEEMod_Load`, que o `elf2mod.x` põe no offset 0 |
| SDK MP/BREW MP | **Evite** em applet do Zeebo: puxa classes que o HLE não tem (ex.: `MemCache1 0x0106e415`) e o módulo morre com `returned 1` |

Regras de ouro:

- Use `BREW 4.0.2 SP19` headers; não misture com BREW MP.
- `elf2mod` exige o **primeiro símbolo de `.text` = `AEEMod_Load`**; o `AEEModGen.c` escolhido
  decide onde o símbolo cai.
- O `.mif` precisa de ClassID igual ao `.bid`, mesmo basename do `.mod`, e ficar ao lado dele.
- Arquivos `.bar`/recursos precisam ser empacotados por ferramenta própria do projeto; não
  invente um `.bar` à mão sem conferir o formato.

## 2. Compilar um applet do zero (C, SDK oficial)

Receita que o `elf2mod` aceita (ajuste caminhos para o seu checkout):

```bash
arm-none-eabi-gcc -c -Os -fno-builtin -ffreestanding -nostdinc -fno-common \
  -march=armv6 -mcpu=arm1136j-s -mapcs-frame -mno-thumb-interwork \
  -mfloat-abi=soft \
  -DDYNAMIC_APP -DBREW_STATIC_APP -DAEE_SIMULATOR=0 '-D__declspec(x)=' \
  app.c AEEModGen.c AEEAppGen.c

arm-none-eabi-ld --emit-relocs -T ../toolset/bin/elf2mod/src/gnu/elf2mod.x \
  -e AEEMod_Load app.o AEEModGen.o AEEAppGen.o -lgcc -o app.elf

WINEDEBUG=-all wine ../toolset/bin/elf2mod.exe -output app.mod app.elf
```

Checklist do ELF antes de empacotar:

- `arm-none-eabi-nm app.elf | grep AEEMod_Load` e o offset no `.mod` (`+0x40` ou `+0x200`
  conforme o tipo de módulo);
- `arm-none-eabi-objdump -d app.elf` — nenhuma instrução VFP/coprocessador 10/11 se você
  compilou soft-float;
- `-fPIC` **não** (GOT é rejeitada pelo `elf2mod`);
- sem libc/newlib no link final de applet pequeno: shims de `memcpy/memset/memcmp/strlen/strcmp`
  e `__errno` se `libm` precisar; gcc gera `memcpy` para cópia de struct;
- se usar C++, compile com `-fno-exceptions -fno-rtti -fno-threadsafe-statics
  -fno-use-cxa-atexit` e forneça `operator new/delete`, `__cxa_*` e o que o runtime pedir.

### `.mif`: formato mínimo e resource-table

- **Mínimo** (60 bytes, applet só): header de `0x20` bytes (magic `0x0011` em +0, offset da
  tabela em +0x10, contagem de seções em +0x14), tabela de bounds e records; applet de 20 B
  `(clsid, 0, app_id(1000), 0, flags)`. Não carrega privilégios nem dependências.
- **Com privilégios/dependências** (`.cif` → `cifc.exe`): use bloco **top-level**
  `Dependencies { 0x0101414E }` para `AEECLSID_CARD0_ACCESS`; `deps = { ... }` dentro de
  `Applet` é ignorado pelo `cifc` 7.10 (compile e descompile para conferir se o byte aparece).
- **Resource-table** usada por homebrew testado em hardware (ex.: projeto Zeebo Backup):
  título `(type 1, id 20)` UTF-16, ícones `(6, 21)` 64×64 e `(6, 23)` 16×16, módulo
  `(0x5000, 0)` com 40 bytes `pack('<6I4H2I', 0x1002, 0,0,0,0,0, privileges, 0, 1, deps_count, 0,0)`
  e `privileges = 0xFFFF`, applet `(0x5000, 2)` 20 bytes `(clsid, 0, 20, 0, 0)`, dependência
  `(0x5000, 3)` = `0x0101414E` + zero final. Pasta/mif/mod com o mesmo stem 8.3-safe; `.sig`
  vazio funciona em testes de homebrew, mas não é assinatura oficial. Isto é receita
  **validada em hardware por terceiros**; confira o seu caso (não é garantia universal).
- `zeebx` acha o ClassID pelo `.mif` irmão; se o `.mif` faltar ou o `.bid` divergir, o erro é
  imediato.

## 3. ZSDK (PAL C++14) e builds fora do Windows

ZSDK é uma biblioteca de plataforma C++14 (`-fno-exceptions -fno-rtti`, orçamento de 32 MB),
com headers públicos sem tipos BREW/GL. Pontos que já custaram tempo:

1. Configure num diretório de build **fora do repo** (scratch), com
   `-DBREW_SDK_ROOT=<scratch>/brew-sdk` e toolchain `arm-none-eabi`.
2. O post-build do CMake roda `tools/elf2mod/elf2mod.exe` diretamente e falha com
   `Permission denied` no Linux. A library e o `.elf` ainda linkam; rode à parte:
   `WINEDEBUG=-all WINEPREFIX=<scratch>/wp wine tools/elf2mod/elf2mod.exe -output X.mod X.elf`
   e o mesmo para `cifc.exe -mif X.mif X.cif`. Só trate o `FAILED` como real se não for esse
   passo de empacotamento.
3. Mudou `tools/elf2mod/elf2mod.x`? Apague os `.elf` antes do ninja: o link não rastreia o
   script.
4. Headers `AEEHIDButtons.h`/`AEEHIDThumbsticks.h` não estão em todo SDK; shims provisórios
   compilam, mas **não provam** IDs de botão. Peça os headers reais antes de afirmar mapeamento.
5. `AEERSA.h` inclui `..\\..\\inc\\X.h` com barras invertidas literais; copie os headers com
   esse nome literal se necessário.
6. C linkado com newlib puxa `.ARM.exidx`, que faz o `elf2mod` falhar com “Symbol not in
   PT_LOAD segment”; o linker script descarta `.ARM.exidx` e libs C pedem
   `-fno-unwind-tables -fno-asynchronous-unwind-tables`.
7. **Ordem de construtores**: o `AEEModGen.c` do `third_party/brew_crt` roda `__init_array`
   no topo de `AEEMod_Load`, **antes** de `g_pvtAEEStdLibEntry` ser setado; construtor que
   chama `MALLOC` pula para PC 0. Setar `g_pvtAEEStdLibEntry = (AEEHelpers*)ph` antes do loop
   resolve.
8. `inc/` com symlinks quebra quando o SDK é copiado para outra máquina (headers resolvem via
   `../../inc`): use `rsync -rL` para brew40/shadow40/inc/sdk40; não copie o SDK MP de 500 MB.
9. Link com newlib/libstdc++: `--specs=<newlib>/nosys.specs`, `-L<newlib dir>`; defina
   `__dso_handle` hidden, `_init`, `_fini` e `_open/_read/_lseek/_fstat/_write` sobre IFileMgr
   se usar stdio.
10. `zeebx` mapeia o diretório do módulo como FS do app, mas rejeita symlinks; use hard link
    para arquivos grandes. PC de falha do `zeebx` mapeia para ELF como `pc - 0x10200`; `pc`/`lr`
    podem ser início de bloco — confirme com bissecção por contagem de chamadas
    (`-finstrument-functions` + ring buffer + stop counter) em vez de confiar num endereço.

Para o build C++ grande (recomp), veja também `native-ports.md` — `-ffp-contract=off`, trick do
`INT32`, libm e `tree.o` de libstdc++ nano são detalhes que mudam o resultado.

## 4. ZSDK: Lua e convenções de API

Fatos do ZSDK que evitam retrabalho (C++14, sem exceções/RTTI, orçamento de 32 MB):

- **Lua embutido** (`zsdk::script::LuaVM`, `third_party/lua` = Lua 5.4.7 MIT) é compilado com
  `LUA_32BITS`: inteiros são 32 bits e estouram em silêncio — use LCGs pequenos, não constantes
  estilo `1103515245`. `print` precisa ser roteado ao Logger: stdout da newlib no Zeebo cai no
  stub de abort do CRT e trava o app. Sandbox só com `base/table/string/math/utf8/coroutine`;
  `dofile`/`loadfile` removidos; `require` só lê `script:/` pelo Vfs, valida nomes e cacheia no
  registry.
- **Paridade de bindings**: `python3 tools/check_bindings.py` exige que cada subsistema em
  `include/zsdk/<x>` tenha header C ABI, bridge e binding Lua, e que cada função C declarada
  esteja ligada no Lua. Ao expor API nova, adicione nas três camadas ou isente explicitamente
  no tool e diga no PR.
- **Convenções já decididas**: `fs::Vfs` com prefixos `home: udata: script: sd:`, rejeita `..`
  em caminhos montados e repassa prefixo não montado ao nativo; save assíncrono sem threads
  (`BeginSaveSlot` copia ≤4096 B, `PumpAsync` escreve por orçamento de frame, header/magic por
  último para save interrompido falhar na validação); Logger com no máximo 4 sinks +
  `FileLogSink` limitado por tamanho (desgaste da NAND); `graphics::Frame` RAII para clear/2D/
  SwapBuffers.
- **Armadilhas de API**: não nomeie método público `GetFreeSpace` (é macro no `windows.h` e
  quebra o build PC; use `GetFreeBytes`). `IFILEMGR_Rename` falha se o destino existe: remova
  antes e mantenha o `.tmp` como cópia de recuperação. Todo app Zeebo deve tratar detecção de
  gamepad e suspend/resume: `IAppDelegate` tem `OnGamepadConnected/Disconnected`; Home (toque
  curto) é `AVK_CLR` e deve mapear para o mesmo botão lógico do HID; o helper oficial marca
  Start e cliques de stick como indisponíveis (Start chega só como `AVK_SELECT`).
- **Estudo de engines**: headers de libdragon/libogc/KallistiOS/ps2sdk/pspsdk são inspiração de
  design; não copie código (licenças). Liste o que foi lido e o que não foi.

## 5. Reverter um `.mod`: Ghidra headless

- Ferramenta: `analyzeHeadless` (Ghidra 12.1 + JDK 21 nos projetos atuais). Em máquina de
  pouca RAM: `MAXMEM=2G` (recomendado rodar em scope com limite de memória/CPU, ex.:
  `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=1G -p CPUQuota=200% nice -n 10`);
  import+export de um módulo de 590 KB custa ~4 min e ~800 MB.
- Import raw: `-loader BinaryLoader -loader-baseAddr 0x10000 -processor ARM:LE:32:v6`.
  **Base 0x10000** (entry `AEEMod_Load` em `0x10040`); confirme com duas provas: entradas de
  função documentadas caem em inícios reais e um padrão de instrução conhecido aparece no
  endereço esperado. **Não** force função em endereço não provado.
- Exporte C com script Ghidra (`DecompInterface.decompileFunction` em loop para um `.c`).
  Re-analise alvos com `-process <nome> -noanalysis -postScript`; import completo só quando
  necessário.
- **Mapear funções sem símbolos**: o binário tem strings de assert/log com nomes de `.c`
  originais (`Shop_Form.c`, `DLQueueDB.c`, etc.). Extraia strings com endereço (base + offset),
  resolva labels `s_..._<addr>` no C decompilado e agrupe cada função pelo `.c` mais citado;
  ~38% de cobertura direta, propague o resto pelo grafo de chamadas.
- O mix ARM/Thumb gera warnings de construtor; ~99% das funções decompilam.
- Endereços de runtime: `VA_ghidra` importada em `0x10000` corresponde a
  `mod_base + (VA_ghidra - 0x10000)`; endereços citados na documentação do zeebx são endereços
  de memória (não file offset).
- Para o **motor de análise** de uma função, leia `references/reverse-engineering.md`; para
  compilar de volta, use a receita acima e teste em boot limpo.

## 6. Onde testar

- `zeebx run X.mod --seconds=3 --trace` lista classes desconhecidas e é o primeiro smoke.
  Ele **não passa pela `Session`**; hooks/patches de sessão precisam de `zeebx session`.
- `zeebx session pkg.zip --seconds=N --keys=ms:b1:900,... --shots=ms,... --dump=out.bmp
  --serial=log --no-end-of-life` quando disponível; veja flags atuais no `--help` do checkout.
- `--keys` dirige o **pad** (IHID), não `EVT_KEY`; para `EVT_KEY` use `--key-names` com os nomes
  do `Key::by_name` (`select`, `right`, `clr`, `confirma`). O `start` do pad chega como
  `AVK_ZB_CONFIRM 0xe064`, não `AVK_SELECT`.
- `--dump-gl=DIR` / `--dump=f.bmp` / `--shots` gravam saída visual; inspecione com agente de
  visão e/ou compare hashes. Capturas longas (centenas de segundos virtuais) vão em background
  e os arquivos são lidos depois.
- O log de jogo/DBGPRINTF e o serial são a fonte para contagens (arquivos abertos, áudio, SQL).
  Não conclua estado de um quadro só; tire dois frames e confira HUD/texto.

## 7. Erros comuns e diagnóstico

| Sintoma | Causa provável |
|---|---|
| `no .mif next to the module says which applet to create` | `.mif` ausente/fora do par ou ClassID divergente |
| `returned 1` ao carregar applet | headers BREW MP em vez de 4.0.2 / `AEEModGen.c` stock / `AEEMod_Load` fora do início |
| `Symbol not in PT_LOAD segment` | `.ARM.exidx` não descartado, libstdc++/newlib puxando seção extra |
| `Permission denied` no build ZSDK | post-build chamou `elf2mod.exe` sem Wine; rode o empacotamento à parte |
| Trap em PC baixo/zero após load | construtor global rodou antes de `g_pvtAEEStdLibEntry` |
| Trap `pc` informado pelo zeebx não bate com ELF | `pc - 0x10200`; `pc` pode ser início de bloco; bisseccione chamadas |
| Jogo abre mas sem input | teclado não alimenta IHID; use `--keys`/pad; confira `GetConnectedDevices` |
| Save antigo mascara mudança | `.zbxstate` restaurou `mem.module` antigo; teste em boot limpo |

## 8. Proveniência

Os comandos e flags acima vêm de experiência medida em projetos abertos (Zeebx, ZSDK, ports
SA1/SA2/RSDK/Daytona, Z-Wheel). Não copie o código-fonte desses projetos para outro com licença
incompatível; adapte o procedimento e mantenha o crédito nas notas do seu repo. Onde a receita
depende de uma versão específica de SDK/ferramenta, registre a versão usada no build.

## Relacionados

- [Plataforma](platform.md) — formato `.mod`/`.mif`, ABI e memória.
- [Emuladores](emulators.md) — como testar o resultado e configurar o Zeebx.
- [Ports nativos](native-ports.md) — o que provar antes/depois de linkar um jogo.
- [Engenharia reversa](reverse-engineering.md) — leitura do binário e vtables.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^brew-sdk-toolset]: BREW 4.0.2 SP19 (headers) e Toolset 7.10 (elf2mod/cifc).
[^zeebx-emu]: ZeebxTeam/zeebx-emu — CLI, loader e loader de módulos.
[^zeebo-wiki]: requeijaum/zeebo-wiki — fatos de plataforma.
