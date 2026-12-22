---
type: Reference
title: Engenharia reversa, ABI e firmware
description: "ABI/vtables, ROMFS/XIP da firmware 1.1.2, LLE, Ghidra, comportamento de shell e regras do zeebo-wiki."
tags: [zeebo, firmware, lle, reverse-engineering, abi, wiki]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki and firmware notes"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator source and docs"
  - id: firmware-notes
    resource: "scope: Zeebo firmware 1.1.2_APPS.bin dumps and zeebo-lle harness notes"
    title: "Firmware and LLE notes"
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97 and BREW 4.0.2 SP19 headers"
    title: "Zeebo Developer Guide 0.97"
---

# Engenharia reversa, ABI e firmware

Os endereços e regras abaixo vêm das notas de firmware/LLE[^firmware-notes], da wiki[^zeebo-wiki], do código/docs do Zeebx[^zeebx-emu] e do Developer Guide/SDK[^zeebo-developer-guide].

## 1. Ponto de partida: o que já é público

Antes de desmontar qualquer coisa, junte as fontes baratas:

- **Headers BREW 4.0.2 SP19** (`sdk/inc/AEE*.h`): assinaturas e ordem de slots do SDK.
- **Zeebo Developer Guide 0.97** e **BREW OEM API Reference**: comportamento documentado,
  limites de memória, IHID, GLES, eventos, áudio.
- **Dumps da firmware `1.1.2_APPS.bin`**: strings, ROMFS, vtables reais, construtores.
- **Wiki (`zeebo-wiki`)**: fatos da plataforma, alguns já verificados por execução; leia antes
  para não refazer e atualize no fim.
- **Código aberto do ecossistema**: Zeebx, Zeebulator, Zeemu, curupira, ZSDK, ports. Leia para
  entender a API e o comportamento; respeite licenças (ver `testing-provenance.md`).

## 2. Vtables e ABI: as leis medidas

- **Ordem de slots é ABI.** Um deslocamento errado não dá erro: lê o argumento errado e
  segue. Use os headers como referência, mas confirme o índice contra a firmware/execução.
- **Lei medida no LLE:** para as chamadas do próprio título, `vtable index = SDK row + 2` em
  `IShell` e `IDisplay`. Exemplos: `IShell` `CreateInstance`=2, `GetDeviceInfo`=4,
  `SetTimer`=11, `CancelTimer`=12, `SendEvent`=21; `IDisplay` `DrawText`=5, `DrawRect`=6,
  `BitBlt`=7, `Update`=8, `GetDeviceBitmap`=17, `SetClipRect`=19, `GetClipRect`=20, `Clone`=21.
- **Exceção medida:** chamadores de widget/forms/btfe indexam o `IDisplay` deles como
  `SDK row + 1` (`DrawText`=4 quando `r1 < 0x10000000`; senão é `GetDestination` do btfe;
  `SetColor`=10 com `r1=1` para texto e cor `RGBVAL` `0xRRGGBBAA`; `DrawRect`=5 com
  `r2=RGB_NONE`; `Update`=7; `SetClipRect`=18; `GetClipRect`=19; `GetDeviceBitmap`=16).
  O “+2” só foi validado nas chamadas do título; o primeiro repaint real de widget só apareceu
  depois de deslocar slots 5..19 em um. **Sempre logue `(família, slot, LR)` e infira pelo
  formato dos argumentos** (rect + cor `0xFFFFFFFF` = DrawRect; uma chamada por repaint =
  Update; `r1=NULL` e depois `r1=&rc` = Set/GetClip). Atualize todos os gates quando mudar um
  trampolim.
- `CreateInstance`:
  - escreva `*ppObj = 0` antes de sondar (semântica AEE); ponteiro velho sobrevivendo a uma
    criação falha faz o chamador dirigir o objeto errado;
  - passe um ponteiro **scratch por profundidade de chamada**, não o do chamador: um módulo
    escreve `0` no que recebe para classe que não implementa, e um módulo pode chamar
    `CreateInstance` recursivamente;
  - `rc == 0 && obj == NULL` é **falha**. Construtor OEM pode retornar 0 sem escrever nada em
    boot inicial e funcionar depois; retry uma/duas vezes é legítimo, e o gate deve conferir o
    objeto criado (ex.: `icm-created`), não apenas logar;
  - ordene: núcleo → módulos ROM em ordem → stub só para o que nenhum módulo implementou.
- `QueryInterface` (slot 2 em interfaces derivadas de `IQI` como `IFont`/`IBitmap`): devolva
  objeto válido + 0, ou `NULL` + `ECLASSNOTSUPPORT (3)`. `0` + `NULL` gera salto para vtable
  nula em `widgets.mod`.
- **AAPCS**: `this` é `r0`; métodos de 4 argumentos usam `r3` para o 4º, não `[sp]`.
- **`rc` e side effects**: `IFILEMGR_Rename` falha se o destino existe (remova antes; mantenha
  `.tmp` para recuperação); `SQL Exec` retorna sucesso mesmo para SQL rejeitado (só loga
  `SQL rejected: ...`) — sucesso de retorno nunca é prova de efeito.

## 3. Firmware `1.1.2_APPS.bin` e LLE

### ROMFS/XIP: não mocke o que já está no ROM

- **ConstFile/ROMFS**: 178 ponteiros em `0x11424B9C..0x11424E64`; descritor de 24 bytes
  `{path_va, 0, payload_size, prefix_size, total_size, data_va}`.
- Módulos XIP embutidos (não são “classes ausentes”): `forms.mod` (`0x10425ED4`, export
  `0x01028E51`), `widgets.mod` (`0x11339580`, exports `0x01028E35`, `0x01028E2A`,
  `0x01028E14` + 50 classes de widget), `isql.mod` (`0x10FAD3C8`, SQLite3 nativo em
  `0x0102C4E8`), `qcsans_ttf.mod` (`0x10BEE0E8`, `0x01035156`), `icontrols.mod`
  (`0x109D08C0`), `imenu.mod` (`0x109D560C`), `framewidget.mod` (`0x106143DC`), fonte
  `fs:/shared/fonts/tectoy.ttf` (`0x113A6BC0`), `aeecontrols.bar` (`0x104B3AA8`). Eles rodam
  in-place em ARM/Thumb no Unicorn; não se reimplementam no HLE.
- **Prefixo de módulo XIP**: `prefix_size = 8`, `[data_va] = 0x00010000`,
  `[data_va+4] = 0x10A7440C`, entrada `AEEMod_Load` em `code_va = data_va + 8` (transição
  `add ip, pc, #1; bx ip` para Thumb).
- **Módulo externo `BREW` v1**: stub de `0x200` bytes em `+0x00..+0x1FF` (`magic = "BREW"`,
  `code_off = 0x200` em `+0x18`); `+0` copia `[mod_base-8, mod_base-4]` para
  `[mod_base+0x1F8, mod_base+0x1FC]` e salta para `mod_base+0x200`. Helpers `[rX, #-4]`
  PC-relativos dentro de `tectoy.mod` leem `code_base - 4`.
- **Mapeamento**: com os PT_LOAD do APPS presentes, `seg12` BSS cobre
  `0x1140C000..0x14903000` e `seg13` `0x14903000..0x14953040`; não mapeie módulo externo
  abaixo de `0x14EA0000`; use `0x16000000+` para evitar `UC_ERR_MAP`.

### Helpers, classes e registro

- `AEEHelperFuncs` em `0x10A7440C`: 117 ponteiros Thumb. `memmove` +0x00, `memset` +0x04,
  `strcpy` +0x08, `strlen` +0x14, wstr* adjacentes rodam nativos. Acoplados ao runtime leem
  TLS L4e UTCB `[0xFF000FF0] -> +4 -> +8 = pIEnv` (`IEnv` slot 4 = `ErrMalloc`, slot 5 =
  context query) ou AppContext: `MALLOC` +0x68 (`0x10D6F945`, bit 31 = `ALLOC_NO_ZMEM`),
  `FREE` +0x6C (`0x11155879`), `REALLOC` +0x74 (`0x10D6F989`), `DBGPRINTF` +0x9C
  (`0x11155861`), `GETUPTIMEMS` +0xB0 (`0x1130A3ED`), `GETAPPINSTANCE` +0xC0 (`0x10989593`),
  `GET_ACTIVE_ISHELL` +0x1D0 (`0x10B9C635`, requerido pelo init do `isql.mod`).
- **CLSIDs core (BREWv4)** em `0x113DB660`/`0x10C3A018`/`0x10C38584`: `0x01001001` DISPLAY,
  `0x01001002` HEAP, `0x01001003` FILEMGR (vtable `0x113E0438`; **não troque 1002/1003**),
  `0x01001011` IConfig (ctor `0x112F2AA9`; sem ele o título ignora `tectoy.cfg`/`uiconfig.xml`),
  `0x01006C05` ZEEBOMCP (`0x11085CB9`, ctor `0x11085CB9`), `0x01011810` ICM
  (`0x10CA68D1`), fontes `0x01012786..88` (`0x10AEC795`), `0x0100104F` IVectorModel
  (`0x105C6560`).
- **Registro de classes** em `0x10C3A018..`: registros de 16 bytes `{clsid, flags, 0, ctor}`;
  system control `0x01006C02` → `0x10E9F93F`.
- `0x0102FA3E` (signal factory do mutex do SQLite) não é exportada por nenhum dos 7 módulos
  XIP; stub só depois que o loop de delegação retornar `ECLASSNOTSUPPORT`.

### Limites atuais do LLE (não prometa além deles)

- `--boot-appmgr` não chega ao AppMgr (roda 5 s headless e fica no boot loop; gate aberto em
  PC=0x14).
- `--applet=<mod>` é roteado para um runner específico de um applet de teste, não é validador
  genérico de `.mod`/MIF.
- `--efs2-ls` varre 69.634 dirents EFS2APPS, mas extração de payload segue em quarentena fora
  de blocos provados.
- Antes de implementar infraestrutura de SD/EFS/AppMgr, leia `notes/EFS_APPMGR_ZWHEEL.md`,
  `notes/SDCC_FIRMWARE_MAP.md`, `tools/cpp/zeebo_sdcard.h`, `zeebo_brew_mif.h`: o projeto já
  carrega bastante disso.

## 4. Applets e comportamento de shell (ex.: Z-Wheel/Tectoy)

Fatos verificados em sessões de shell BREW (servem para outros applets que imitam o shell):

- O applet é event-driven; **se não há timer armado nem trabalho pendente, a sessão encerra**
  (“the Z-Wheel exited at 0 ms”). Menu só de eventos precisa de timer periódico (ex.: 33 ms)
  que redesenha; em headless, um shell que para de desenhar ao repouso não recebe keys e vai
  até o cap de ~110 s. Faça o modo “quieto” opt-in e prove input na janela/console antes.
- Catálogo/DB: `ISHELL_CreateInstance(0x0102c4e8)` = ISQLMgr; `Open(name, &db, flags)` cria
  arquivo vazio se não existir — teste com `IFILEMGR_Test("fs:/mod/<id>/<file>")` antes de abrir
  banco que você não empacotou. Nome de banco `tt_game_info` sem `.db`; outros com `.db`. Tabela
  de preferências `PREFSINFO` colunas `name, strValue, dwValue, flags`.
- `TITLETEXT.lang_id` pt = decimal `538997872` (`0x20207470`); um hex antigo de wiki estava
  errado.
- Teclas Zeebo: LEFT/RIGHT/UP/DOWN = `0xe033/34/31/32`, SELECT `0xe035`, confirma (b1)
  `0xe064`, back (b2) = `AVK_CLR 0xe030`. Botão HOME do pad é UID próprio.
- Boxart: `assets/games/<game_id>/boxart.bmp` 160×227, aberto por
  `ISHELL_LoadImage("fs:/mod/274755/<boxart_path>/boxart.bmp")`, desenhado por `IImage_Draw`.
- `ISHELL_StartApplet(clsid)` aparece no log como `launch: 0x... -> <rom.zip>`.
- Áudio de shell: `ISHELL_CreateInstance(AEECLSID_MEDIAUTIL)` + `IMEDIAUTIL_CreateMedia` com
  `AEEMediaData{MMD_FILE_NAME, path}` decodifica WAV/MP3 do pacote; mantenha um pool fixo de
  efeitos e valide com captura.
- Antes de qualquer teste que remova/substitua arquivo de perfil (catálogo, prefs), salve
  cópia com `sha256sum`, restaure e compare o hash.
- Empacotar applet/shell: não execute scripts que fazem `rm -rf` do build se houver evidência
  a preservar; crie pacote em scratch copiando o ZIP e substituindo só a entrada do módulo.
  Nunca publique pacote contendo assets OEM.

## 5. Z-Wheel não é o volante

O **Z-Wheel** (`tectoy.mod`, App ID 274755, ~577 KB) é o **shell/loja OEM**: carrossel, Setup,
Shop, SQLite, `tectoy.ttf`, capas. Não é o acessório volante. No console físico, sob o AppMgr,
o heap BREW livre mede ~31.895 KB (~31,15 MiB); ao lançar um jogo via `ISHELL_StartApplet`, a
Z-Wheel continua carregada mas trata `EVT_APP_SUSPEND` (`0x00082538` em `tectoymain.c`)
destruindo widgets/capas/fonte/catálogo/áudio/timers, custando ~630–700 KB (~30,4–30,5 MiB
livres para o jogo). O fonte oficial do Zeebx (`zeebx-emu`, branches `main`/`dev`) é referência
melhor que engenharia reversa de headers antigos.

## 6. Ghidra e leitura de binário

- Setup e flags estão em `toolchain-mod.md`. Para funções sem símbolo, use strings de log com
  nome de `.c` para mapear ~38% direto e propague pelo grafo.
- **Não crie função em endereço não provado**: gera decompilado lixo no meio de função.
- Endereços de doc do zeebx são endereço de memória; base Ghidra `0x10000` converte para
  runtime com `mod_base + (VA - 0x10000)`.
- Para crash sem símbolo no `zeebx`: `pc` reportado corresponde a ELF `pc - 0x10200` (em alguns
  alvos); `pc`/`lr` podem ser início de bloco — use bissecção por `-finstrument-functions` +
  ring buffer + stop counter em vez de confiar em um endereço.
- Para LLE/Unicorn, valide a interpretação de instrução e o mapa de memória com um gate de
  execução (endereço/PC/objeto criado), não apenas com o decompilado.

## 7. `zeebo-wiki`: publicar fatos sem furos

Ao atualizar a wiki pública (páginas em `z33b0tek/pages/*.md`):

- **Idioma**: inglês (um rascunho em português foi devolvido para reescrita).
- **Conteúdo**: descreva a **plataforma**, não um emulador específico; não cite o nome de uma
  implementação no texto público.
- **Estilo**: uma sentença por linha; prosa com menos de 180 caracteres; todo H2 com ≥3
  linhas e ≥60 palavras; `Evidence:` fechando cada seção de prosa com arquivo/offset; fatos
  externos (stacks nomeadas, SDR) marcados como trabalho de terceiros.
- **Cuidados do reflow**: `reflow.py` trata `.` e `;` como fim de frase (cada cláusula em sua
  linha; tabelas são isentas); ele também quebra período seguido de maiúscula dentro de code
  span — feche o span antes do ponto ou cite em dois spans. Rode até `0 line(s)`.
- **Gates**: `python3 tools/reflow.py --check pages/<pagina>.md`, `python3 tools/audit.py pages`,
  `python3 gen.py` (espera `lint clean`).
- **Página nova só aparece se estiver em `GROUPS`** no `gen.py` (sidebar/índice); adicionar ao
  grupo certo, gerar e conferir `grep 'href="<pagina>.html"' site/index.html`.
- **Publicação é CI**: push em `main` dispara `.github/workflows/pages.yml`; confirme com
  `gh run list --limit 2`, `gh run view <id> --json conclusion`, e `curl` da página publicada
  (200 + link). `site/` é build gitignored; nunca commite.
- `pages/14-open-questions.md` é o registro de unknowns/ideias: perguntas em tabela
  `Question | Evidence that would close it`, ideias em `Opening | Grounding | First step`;
  `## Method` fica por último, novas seções antes.
- Confira os nomes de headings antes de referenciar “a seção X” (inventar nome de seção passa
  nos gates e só aparece na auditoria).

## 8. Disciplina de evidência em RE

- Cada afirmação `[CONF]` tem arquivo + offset/endereço ou log reproduzível; hipótese não vira
  fato por repetição.
- Um stub que “funciona” no emulador pode estar mascarando código real do ROM; antes de manter
  stub, prove que a delegação retornou `ECLASSNOTSUPPORT` ou que o módulo não está no dump.
- Uma execução com `rc == 0` e objeto NULL/telemetria vazia é falha; gateie o estado e o log.
- Reverse-engineering de binário OEM é para entender formato/comportamento; não copie código
  para projeto clean-room nem distribua o binário. Mantenha fontes e licenças registradas.

## Relacionados

- [Plataforma](platform.md) — BREW, ABI/vtables e formatos reversíveis.
- [Emuladores](emulators.md) — HLE vs LLE e limites do modelo.
- [Toolchain](toolchain-mod.md) — Ghidra, `elf2mod`, `.mod`/`.mif`.
- [Evidência e proveniência](testing-provenance.md) — licenças, fontes e rigor de afirmação.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^firmware-notes]: Notas e harness de LLE sobre a firmware 1.1.2 (APPS/AMSS).
[^zeebo-wiki]: requeijaum/zeebo-wiki — wiki de plataforma e firmware.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — fonte e docs do emulador.
[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 e headers BREW 4.0.2 SP19.
