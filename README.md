# Zeebo Dev Skill

Skill para agentes de código (Claude Code, Codex, Hermes e derivados) e guia de bolso para quem
está começando a mexer com o **Zeebo** e o **Qualcomm BREW 4.0.2**.

A ideia é juntar num lugar só o que aprendemos construindo emuladores, ports nativos, mods BREW,
ferramentas de assets e captura de controles: fatos da plataforma, receitas que funcionam,
armadilhas que custam horas e a disciplina de evidência deste tipo de projeto.

> Isto é uma skill de **conhecimento e método**, não um dump de código. O código, os scripts de
> build e o estado atual vivem em cada repositório de projeto. Quando a skill e o checkout atual
> divergirem, confie no checkout e atualize a skill.

## O que tem aqui

- `SKILL.md` — a skill propriamente dita (formato Hermes/Claude: descrição curta, seções
  padronizadas e roteamento para as referências). Comece por ela.
- `index.md` — catálogo OKF v0.3 do bundle, com descrição de cada conceito (divulgação
  progressiva: leia o índice antes de abrir páginas).
- `references/*.md` — conceitos OKF: cada arquivo tem frontmatter (`type`, `title`,
  `description`, `tags`, `status`, `generated`, `sources`), footnotes e links cruzados; estão
  em `status: draft` até revisão humana (`verified`).
  - `references/platform.md` — hardware, BREW 4.0.2, ABI/vtables, memória e formatos.
  - `references/emulators.md` — HLE × LLE, arquitetura do Zeebx, backends de CPU e determinismo.
  - `references/toolchain-mod.md` — ARM/BREW, `elf2mod`, `cifc`, SDKs, Ghidra e empacotamento.
  - `references/native-ports.md` — port nativo de jogos/decomps, M0/M1, memória, coroutines, CNK.
  - `references/audio-video-assets.md` — áudio, MIDI, vídeo, GLES/ATITC e otimização de assets.
  - `references/hid-controllers.md` — IHID, `hid_devices.cfg`, Dragon, Z-Pad e Boomerang.
  - `references/reverse-engineering.md` — Ghidra, strings, ROMFS/XIP, LLE e `zeebo-wiki`.
  - `references/testing-provenance.md` — evidência, testes, determinismo, licenças e PRs.
  - `references/coverage-and-start.md` — cobertura, lacunas e primeiro dia no Zeebx.
- `AGENTS.md` — schema LLM-wiki do bundle: camadas fonte/wiki, frontmatter, links, operações de
  ingest/query/lint e write gates para agentes que mantêm o conhecimento.
- `CONTRIBUTING.md` — fluxo de contribuição, gates e regras de proveniência.
- `CLAUDE.md` — ponteiro curto para `SKILL.md`/`AGENTS.md`/`index.md` no Claude Code.
- `NOTICE.md` — proveniência: SDK proprietário, projetos open source e limites da licença MIT.
- `log.md` — histórico cronológico das mudanças do wiki (formato do padrão LLM-wiki).
- `scripts/okf_lint.py` — lint do perfil do bundle (mais estrito que OKF em alguns campos;
  não substitui o validador oficial): frontmatter, atores, fontes, links relativos, índices,
  log e frontmatter/skill do Hermes.
- `tests/test_okf_lint.py` — testes unitários do lint.
- `.github/workflows/okf.yml` — CI: lint do perfil, testes do lint e validador oficial OKF v0.3
  fixado por commit.

## Instalação

### Claude Code

Clone o repositório como uma skill do usuário (ou do projeto):

```bash
# skill global
git clone git@github.com:requeijaum/zeebo-dev-skill.git ~/.claude/skills/zeebo-dev

# ou dentro de um projeto
git clone git@github.com:requeijaum/zeebo-dev-skill.git .claude/skills/zeebo-dev
```

O Claude Code descobre `~/.claude/skills/<nome>/SKILL.md` automaticamente; os arquivos em
`references/` são carregados sob demanda. Se preferir não clonar, copie a pasta para
`~/.claude/skills/zeebo-dev/`.

### Hermes / outros agentes

Coloque a pasta (ou um symlink) num diretório de skills, por exemplo:

```bash
ln -s "$HOME/projects/zeebo-dev-skill" \
  "$HOME/.hermes/skills/project-specific/zeebo-dev"
```

Para qualquer outro agente que leia `SKILL.md` por convenção, clone o repo e aponte a
ferramenta para a pasta. Se o agente não tiver suporte a skills, `SKILL.md` continua sendo um
bom guia de entrada: leia-o inteiro e depois consulte `references/` conforme o assunto.

## Como usar

1. Leia `SKILL.md` antes de mexer em código.
2. Para navegar como wiki/OKF: abra `index.md` (ou `references/index.md`), escolha o conceito
   pela `description` e abra só o arquivo relevante (ex.: `references/hid-controllers.md` para
   controle USB; `references/toolchain-mod.md` para compilar `.mod`).
3. Confirme no repositório alvo o estado atual: `git status`, branch, docs e testes.
4. Antes de contribuir, rode `python3 scripts/okf_lint.py` e
   `python3 -m unittest discover -s tests -v` (instale `pyyaml` se o ambiente não tiver). O
   CI também roda o validador oficial OKF v0.3; o lint local é um perfil mais estrito em alguns
   campos, mas não substitui o oficial.
5. Se descobrir algo que a skill não sabia ou que mudou, siga `AGENTS.md`: atualize o conceito
   afetado, `sources`, links, os índices e registre no `log.md` no mesmo PR.

### Por que OKF + LLM-wiki?

O repositório nasceu como uma skill estática, mas o padrão **LLM-wiki** (fontes imutáveis →
wiki compilado → schema/operações) e o **Open Knowledge Format v0.3** (Markdown + YAML
frontmatter com `type`, `sources`, `generated`, `verified`, `status`, `index.md`/`log.md`)
tornam o conhecimento consultável e mantível por qualquer agente, não só pelo autor. Por isso:

- `references/*.md` são conceitos tipados, com fontes e links cruzados (o grafo é navegável).
- `index.md` é o catálogo para divulgação progressiva; `log.md` é o histórico.
- `AGENTS.md` define ingest/query/lint e write gates; `SKILL.md` continua sendo a porta de
  entrada para execução de tarefa e segue o padrão Hermes/Claude (descrição ≤60 caracteres,
  seções `When to Use`/`Prerequisites`/`How to Run`/`Quick Reference`/`Procedure`/`Pitfalls`/
  `Verification`).
- `sources` cita os repositórios/documentos reais e o corpo usa footnotes nas afirmações
  principais; `status: draft` fica até revisão humana e `verified` só é preenchido por revisão
  humana (`human:<id>`) — agentes não declaram revisão humana.

## Princípios

- **Proveniência e licença** antes de copiar qualquer coisa. Clean-room, sem ROMs/firmware/dumps
  no git.
- **Afirmação vem com medida**: pixel, WAV, hash, log, memória. HLE não é hardware.
- **Não medido é não medido**: lacunas explícitas são melhores do que uma impressão bonita.
- Documentação em português (pt-BR), com termos técnicos em inglês quando são o nome real.

## Contribuindo

Pull requests são bem-vindos: correções factuais, receitas melhores, referências novas e
armadilhas que você pagou para aprender. Mantenha o estilo: frases diretas, comando pronto,
evidência quando houver, e marque claramente o que é HLE, o que é hardware e o que ainda não
foi medido.

Não inclua neste repo:

- ROMs, firmwares, dumps de NAND/RAM, executáveis OEM ou assets de jogos;
- tokens, chaves, senhas, IPs internos ou caminhos pessoais de máquina;
- código copiado de projetos com licença incompatível.

## Licença

MIT — veja [LICENSE](LICENSE). Os fatos técnicos foram destilados de documentação pública,
medições próprias, SDK/documentação proprietários do Zeebo/BREW usados apenas como referência
e projetos de código aberto compatíveis; não há SDK, firmware, ROM, código proprietário nem
assets de jogos neste repo. Leia [NOTICE.md](NOTICE.md) para a separação entre a licença MIT
do conteúdo original e os materiais de terceiros.
