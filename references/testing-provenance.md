---
type: Playbook
title: Evidência, testes, licenças e fluxo de trabalho
description: "Escada de evidência, determinismo, licenças/proveniência, ambiente de build e disciplina de Git/PR."
tags: [zeebo, testing, evidence, licenses, provenance, workflow]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: build, tests and docs/AGENTS.md"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
  - id: project-measurements
    resource: "scope: project measurement logs and incident notes (2026)"
    title: "Project measurements"
---

# Evidência, testes, licenças e fluxo de trabalho

A escada de evidência combina o guia[^zeebo-developer-guide], regras/docs do Zeebx[^zeebx-emu], notas da wiki[^zeebo-wiki] e medições do projeto[^project-measurements].

## 1. A regra da casa: afirmação vem com medida

Neste domínio é fácil escrever uma frase plausível e ela virar “fato” no próximo handoff. O
padrão é: toda afirmação relevante aponta para um instrumento, um arquivo, um log ou um hash.
Sem isso, escreva explicitamente **não medido / hipótese**.

Escada de evidência (do mais fraco ao mais forte para cada tipo de afirmação):

| Afirmação | Evidência fraca | Evidência boa |
|---|---|---|
| Compila/empacota | `exit 0` | binário gerado, ELF sem VFP, `.mod` com `AEEMod_Load` no offset esperado, ClassID no `.mif` confere |
| Carrega/roda | “abriu” | log de `EVT_APP_START`, contagens, sem trap; segundo boot limpo |
| Renderiza | screenshot único | dois frames em momentos diferentes, HUD/texto esperado, hash/contact sheet, log correlacionado |
| Input | “respondeu” | botão nomeado correto no log + efeito visível; para pad, IHID/HLE separado do teclado |
| Áudio | `Play` retornou 0 | WAV capturado, duração/energia/forma de onda comparadas com referência no host; loop verificado |
| Memória | soma no papel | `sizeof` no ABI alvo + log de pico/heap + execução sob carga real |
| Performance | “parece mais rápido” | tempo de parede + nº de quadros/instruções + mesma saída (hash) antes/depois |
| Hardware | “funciona no zeebx” | teste no console físico, com versão do build e do pacote; declarar HLE se não passou por hardware |

Regras derivadas:

- **HLE ≠ hardware.** Resultado em zeebx é “em zeebx” até prova em console; limitações de
  heap/QDSP/GPU/IHID/NAND não são exercitadas pelo HLE do mesmo jeito.
- **Um caminho não exercitado não foi verificado.** Hash igual entre builds pode significar que
  a cena não executou o código; force a condição (debug/título, checkpoint) e confirme no log.
- **Cuidado com instrumento**: tempo de chamada de API no emulador pode incluir só o corpo e não
  o custo de halt/reentrada do JIT; tempo em `gl*` mede submissão/espera da CPU, não GPU;
  `GL_RENDERER` e extensão anunciada não provam o SoC nem performance.
- **Não extrapole folga**: 32 MiB de heap com módulo dentro é o limite documentado; se um jogo
  mediu outra folga, não conclua que outro título tem a mesma. Heap de outros emuladores (ex.:
  64 MB) não é o do Zeebo.
- **Log não é prova de ordem/estado**: linhas iguais podem ser colapsadas `(Nx)`; ponha número
  de sequência quando a ordem importar; contadores em potência de 2 para não estourar a quota.
- **Hipótese rejeitada também é resultado**: registre o que foi testado e descartado (ex.: o
  manifesto `.zeebx-pacote` não explica o determinismo; não invente causa sem instrumento).

## 2. Determinismo e cache

- O quadro do Zeebx é reproduzível bit a bit **com o mesmo estado do cache de extração**.
  Mesma ROM com cache quente = mesmo número de instruções; cache recém-extraído pode deslocar
  `CreateInstance` e heap (medido: 760.815 vs 760.921 instruções, 64 bytes de heap). Aqueça o
  cache antes de comparar.
- Compare checkpoints abaixo do plateau headless; acima dele o guest ocioso varia naturalmente.
- Save state `.zbxstate` guarda o `mem.module` inteiro; validar código novo com state antigo é
  testar o código antigo. Boot limpo sempre.
- Ao comparar builds, fixe: binário, flags de build, áudio ligado/desligado (ex.: o mesmo
  `check.sh` pode terminar com áudio OFF se `AUDIO=1` não estiver no ambiente), título/debug e
  aquecimento de cache.

## 3. Tipos de teste que valem a pena

- **Unitário no host** para lógica pura (parser, cache de páginas, decodificador, tabela de
  offsets); rápido, pega regressão lógica.
- **M0/M1 no emulador** (ver `native-ports.md`): applet mínimo, sonda de arquivos, sonda de
  áudio; separa empacotamento/plataforma do jogo.
- **Diff/replay determinístico**: capturar frame/estado em dois builds, comparar hash/bytes;
  `--dump-gl`, `--shots`, `--dump`, dumps de áudio e logs. Contact sheet com PIL + visão para
  avaliar visualmente; brilho médio antes para achar preto/flicker.
- **Teste de contagem/quota**: verificar quantos arquivos foram abertos, quantas classes
  desconhecidas apareceram, se todos os `.ovl` linkaram, se há indefinidos/duplicados; gates
  devem falhar de verdade (induzir falha e ver o gate cair).
- **Verificação de integridade de artefato**: `sha256sum`, `readelf`/`objdump`/`nm`, tamanhos,
  contagem de arquivos, hash antes/depois de instalar pacote.
- **Teste de hardware** para o que alega hardware: versão do build no log, procedimento
  reproduzível, o que não foi testado listado.

## 4. Ambiente de build e recursos

- Máquina de desenvolvimento pode ter `/` e `/tmp` quase cheios (tmpfs) e RAM curta. Builds
  pesados e dumps vão em disco de trabalho designado, nunca em `/`/`/tmp`.
- Em build Rust pesado use `CARGO_BUILD_JOBS=1`; confira `free -m` antes; evite dois builds
  grandes em paralelo; não mate processo com `SIGKILL` — prefira `TERM`/`CONT` e espere.
  Processos de background de sessão podem morrer no restart do gateway; para trabalho
  durável use serviço/gerenciador do host.
- Cuidado com `CARGO_TARGET_DIR` compartilhado entre worktrees (ver `emulators.md`): pode
  rodar o binário do outro checkout e te enganar.
- Build/deploy em outro host: registre o caminho/artefato e puxe logs; não presuma que um
  subagente que disse “enviado com sucesso” realmente entregou — verifique o arquivo/URL/ID.
- Operações destrutivas (apagar build, substituir pacote instalado, matar processo do usuário)
  precisam de autorização explícita; preserve cópia/hash do que vai mexer.

## 5. Licenças e proveniência

| Projeto | Licença | Regra prática |
|---|---|---|
| **Zeebx / zeebx-core** | GPL-2.0-or-later | Pode ler para entender comportamento; PR segue regras do repo (GPL-2.0-or-later, sem GPL-2.0-only) |
| **Zeebulator** (fork/base) | GPLv3 (base de marcelotanisho) | Código GPLv3; cuidado ao misturar com GPLv2-only |
| **Zeemu** | GPL-3.0 | Idem |
| **curupira** | MIT | Estudar, **nunca copiar** para projeto GPL/outro |
| **ZSDK** | sem arquivo de licença | Ler estrutura de `zeebo_input.cpp` etc.; não copiar sem autorização |
| **Infuse** | fechado | Só oráculo black-box; não redistribuir |
| **Jogos/ROMs/firmware/assets OEM** | proprietário | Não commitar, não publicar; clean-room |

Regras:

- Fatos técnicos e formatos podem ser reimplementados a partir de observação/API; **código**
  não se copia entre licenças incompatíveis.
- Texto/config de terceiros (tabelas de controle, cfgs, listas) também tem licença; não assuma
  “é dado, é livre”. Mantenha `SOURCES.md`/notas de origem e não redistribua arquivos brutos
  sem verificar termos.
- Em repo GPL, verifique se uma dependência nova é compatível e se o THIRD-PARTY-NOTICES acompanha
  o lock; em PR de emulador, não inclua código GPL-2.0-only se o binário resultante é GPLv3.
- Nada de chaves, tokens, senhas, dados pessoais, IPs internos ou caminhos de máquina em repo
  público. Antes de push, varra o diff (strings/segredos). Se um segredo vazou, não tente
  “resolver” reescrevendo histórico sem aprovação do dono.

## 6. Git, commits e PRs

- Trabalhe em branch/worktree própria; não altere o checkout principal de outro trabalho.
  `git worktree remove` antes de `add` ao mover entre sistemas de arquivos.
- Confira `git status --short`, `git diff --stat`, `git diff --check` antes de commit. Não
  commite build, dumps, logs, saves, `.env` ou artefatos grandes.
- Mensagem de commit no Zeebx: **frase declarativa em português**, sem prefixo conventional no
  histórico recente; o corpo explica o porquê, não repete o diff. Em outros repos, siga o estilo
  local.
- PR: corpo com Summary, Verification (comandos e número de testes **reais**, separando novos de
  re-executados) e “Not measured / follow-ups”. Revise o corpo contra o diff/base atual antes
  de pedir revisão; não copie frases de PR antigo sem conferir.
- `gh pr edit --body-file` pode falhar silenciosamente em repositórios com Projects classic;
  use a API REST (`gh api --method PATCH repos/O/R/pulls/N -F body=@arquivo`) e confirme o
  tamanho/campo relido.
- CI só por `workflow_dispatch` não é falha; diga “sem checks” em vez de inventar. Se um
  workflow só roda na tag (APK Android, core ARM), avise que falta disparar antes da tag.
- Em revisão: status honesto (o que passou, o que falhou pré-existente, o que não foi
  medido). Não abuse de PRs abertos sem revisão; espere ou pergunte antes de empilhar mais um.
- Auditoria de PR: compare `commits`, `files`, `mergeable/mergeStateStatus`, `reviews` e
  comentários com o estado real do git; um PR MERGEABLE/CLEAN não substitui revisão humana.

## 7. Segurança e postura

- Pergunta melhor que palpite: se não dá para saber (ex.: se um controle reporta hat como
  tecla ou eixo, se uma licença permite redistribuir cfg), diga qual instrumento/fonte
  resolveria em vez de escolher o caminho mais provável.
- Prefira a opção de maior ambição/escopo quando o usuário pedir o máximo, mas mantenha
  incrementalismo apenas onde ele reduz risco real; não ofereça “conservador” por reflexo.
- Trabalhe em paralelo quando as tarefas são independentes (ex.: subagentes para pesquisa),
  mas trate resultado de subagente como auto-relato: confira o artefato/arquivo/URL antes de
  dizer que existe.
- Não interrompa trabalho do usuário sem autorização; ao pausar build/processo, verifique que
  não ficaram `cargo`/`rustc`/`cc1` órfãos se o pedido foi parar.
- O que não se mediu continua marcado como não medido — inclusive nesta skill. Atualize-a
  quando aprender algo novo.

## Relacionados

- [Plataforma](platform.md) — limites de hardware e plataforma que viram critério de teste.
- [Emuladores](emulators.md) — determinismo, cache e save state no Zeebx.
- [Ports nativos](native-ports.md) — M0/M1, áudio e gates de port.
- [Áudio, vídeo e assets](audio-video-assets.md) — como provar som/vídeo e otimizar assets.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — build, testes, docs/AGENTS.md.
[^zeebo-wiki]: requeijaum/zeebo-wiki.
[^project-measurements]: Logs de medição e notas de incidentes dos projetos (2026).
