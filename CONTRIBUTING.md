# Contribuindo

Obrigado por contribuir com o Zeebo Dev Skill. Este repositório é ao mesmo tempo uma skill de
agente (Claude Code, Hermes, Codex) e um bundle OKF v0.3; leia `SKILL.md` para executar uma
tarefa e `AGENTS.md` para entender o schema e as operações do wiki.

## Antes de editar

1. Leia `AGENTS.md` (regras de escrita, write gates, operações de ingest/query/lint) e
   `index.md` (mapa dos conceitos).
2. Instale as dependências do lint: Python 3 + PyYAML (`python3 -m pip install pyyaml`).
3. Não inclua ROMs, firmware, dumps, binários OEM, imagens, headers/trechos do SDK
   proprietário, tokens, senhas, dados pessoais ou caminhos de máquina. Leia `NOTICE.md`.
4. Não copie código de projetos com licença incompatível; para fatos, resuma e registre a
   fonte em `sources`, com footnote quando for uma afirmação específica.

## Fluxo de uma contribuição

1. Atualize o conceito afetado de forma cirúrgica; preserve o que não entende.
2. Se o tema merecer página própria, crie `references/<slug>.md` com frontmatter OKF completo
   (`type`, `title`, `description`, `tags`, `status`, `generated`, `sources`), links
   relacionados e fontes.
3. Atualize `index.md`, `references/index.md` e `log.md` (data mais recente primeiro).
4. Atualize `generated.at` se o conteúdo mudou de sentido; não preencha `verified` sem uma
   revisão humana real (`human:<id>`).
5. Rode os gates:

```bash
python3 scripts/okf_lint.py
# validador oficial OKF v0.3 (requer clonar open-knowledge-format/open-knowledge-format):
python3 /caminho/para/open-knowledge-format/skills/okf-generate/scripts/validate.py .
git diff --check
```

6. Abra um PR explicando o que mudou, a fonte e o que não foi medido. O CI roda o lint do
   perfil do bundle e o validador oficial; warnings W120 para `README.md`, `AGENTS.md`,
   `CLAUDE.md`, `SKILL.md` e `NOTICE.md` são esperados (são documentação, não conceitos OKF).

## Dúvidas de escopo

- O repo mistura conhecimento geral de Zeebo/BREW com exemplos dos nossos ports e do Zeebx.
  Ao adicionar receita específica de um checkout, diga o projeto e o caminho exatos; não
  faça o leitor supor que aquele arquivo existe neste repositório.
- Se um fato é medição local, sem URL pública, use `resource: "scope: ..."` em `sources` e
  explique na footnote como reproduzir.
- Discussões de licença/proveniência devem passar por uma pessoa responsável; veja
  `NOTICE.md`.

## Código de conduta

Seja direto e respeitoso. Prefira evidência a opinião e “não medido” a uma afirmação
arredondada. Não divulgue dados de terceiros sem permissão.
