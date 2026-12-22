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

- `SKILL.md` — a skill propriamente dita. Comece por ela.
- `references/platform.md` — hardware, BREW 4.0.2, ABI/vtables, memória e formatos.
- `references/emulators.md` — HLE × LLE, arquitetura do Zeebx, backends de CPU e determinismo.
- `references/toolchain-mod.md` — ARM/BREW, `elf2mod`, `cifc`, SDKs, Ghidra e empacotamento.
- `references/native-ports.md` — port nativo de jogos/decomps, M0/M1, memória e coroutines.
- `references/audio-video-assets.md` — áudio, MIDI, vídeo, GLES/ATITC e otimização de assets.
- `references/hid-controllers.md` — IHID, `hid_devices.cfg`, Dragon, Z-Pad e Boomerang.
- `references/reverse-engineering.md` — Ghidra, strings, ROMFS/XIP, LLE e `zeebo-wiki`.
- `references/testing-provenance.md` — evidência, testes, determinismo, licenças e PRs.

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
2. Abra só a referência relevante para a tarefa (ex.: `references/hid-controllers.md` para
   controle USB; `references/toolchain-mod.md` para compilar `.mod`).
3. Confirme no repositório alvo o estado atual: `git status`, branch, docs e testes.
4. Se descobrir algo que a skill não sabia ou que mudou, atualize a skill no mesmo PR do
   projeto quando fizer sentido, ou abra uma contribuição aqui.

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
medições próprias e código aberto compatível; não há código proprietário aqui.
