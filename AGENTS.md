# AGENTS.md — manutenção do bundle Zeebo Dev Skill

Este arquivo é o **schema** do wiki no sentido LLM-wiki: diz a um agente como o conhecimento é
organizado e como ingest, query e lint devem funcionar. Ele também convive com o padrão de
skill do Hermes Agent (`SKILL.md`). Leia `SKILL.md` antes de executar uma tarefa; leia este
arquivo antes de editar o conhecimento.

## Camadas

- **Fontes imutáveis**: os documentos originais vivem fora deste repositório — checkouts dos
  projetos (`zeebx-emu`, `zeebx-core`, `zeebo-lle`, `zeebo-wiki`, ports, ZSDK), dumps de
  firmware/medições e documentação pública. Não edite uma fonte para “corrigir” o wiki; a fonte
  é a verdade e o wiki é o resumo compilado.
- **Wiki compilado**: os conceitos em `references/*.md` (mais `SKILL.md`, que é a skill de
  entrada e não é um conceito OKF). Cada conceito tem frontmatter YAML e um corpo Markdown.
- **Navegação**: `index.md` (raiz) e `references/index.md` são os catálogos de divulgação
  progressiva; `log.md` é o histórico cronológico; `README.md` explica instalação;
  `scripts/okf_lint.py` é o gate estrutural.
- **Sem `raw/` local**: as fontes são externas e citadas em `sources`. Se um dia forem
  adicionadas cópias brutas, coloque-as em `raw/` e trate-as como imutáveis; nunca as edite.

## Metadados dos conceitos (OKF v0.3 + perfil deste bundle)

Obrigatório em todo conceito:

```yaml
type: Reference          # ou Playbook; string livre, sem registro central
title: Título curto
description: Uma frase sobre o que o conceito responde.
tags: [zeebo, brew, ...]
status: stable           # draft | stable | deprecated (neste repo: draft até revisão humana)
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: fonte-externa
    resource: https://...   # URL absoluta, path no bundle ou descritor de escopo
    title: Rótulo humano
```

Campos opcionais e regras:

- `sources`: cada entrada precisa de `resource`; `id` é obrigatório na prática quando o corpo
  cita a fonte. Para atribuir uma afirmação específica, use footnote Markdown com o rótulo
  igual ao `id` (`...[^fonte-externa]` + `[^fonte-externa]: Título`). Se citar um `id`, ele
  deve existir em `sources`.
- `generated.at` muda em edição significativa de conteúdo; não em correção de formatação.
- `verified`: só o **ser humano** que revisou deve gravar
  `verified: { by: "human:<id-do-revisor>", at: "..." }` (ou lista). Agente não declara revisão
  humana. Sem `verified`, o conceito fica no tier unverified — e isso é honesto.
- `status`: use `draft` para rascunho ainda não revisado, `stable` para conhecimento pronto
  para consumo, `deprecated` + `superseded_by` ao aposentar/mover um conceito (mantenha o
  arquivo antigo como stub).
- `stale_after`: só use quando houver uma data de revisão real; não invente TTL.
- `type`: mantenha o vocabulário pequeno deste bundle (`Reference`, `Playbook`; use
  `Attested Computation` só se houver computação executável com atester).

## Links e arquivos reservados

- Links entre conceitos são Markdown relativo (`[Toolchain](toolchain-mod.md)`) ou a partir da
  raiz do bundle (`[/references/platform.md](/references/platform.md)`). Links externos podem
  ser URL absoluta. Não use wikilinks `[[...]]` no bundle (não é OKF).
- `index.md` e `log.md` são reservados em qualquer diretório; nunca use esses nomes para um
  conceito. `index.md` de subpasta não leva frontmatter; o da raiz leva apenas metadados do
  bundle (`okf_version`, `title`, `description`, `license`, chaves de extensão).
- `SKILL.md`, `README.md`, `AGENTS.md` e `CLAUDE.md` não têm `type` e não são conceitos OKF —
  o consumidor deve ignorá-los como conceito, mas eles continuam válidos no repositório.
- Conteúdo em `.md` que não seja conceito, quando não tem frontmatter, é aceito e ignorado;
  mesmo assim o lint deste repo valida links dele para pegar link quebrado.

## Operações

### Ingest (adicionar/compilar conhecimento)

1. Leia a fonte nova e identifique quais conceitos de `references/` são afetados; um facto
   novo pode tocar vários (ex.: um achado de HID toca `hid-controllers.md` e
   `native-ports.md`).
2. Atualize os conceitos afetados de forma cirúrgica; adicione o `id`/`resource` da fonte em
   `sources` e use footnote para a afirmação específica. Se a fonte contradiz uma afirmação
   existente, **não apague em silêncio**: registre a contradição e a evidência (ou marque o
   trecho como não resolvido) até que uma fonte primária ou o dono humano decida.
3. Se o conhecimento novo merece página própria (assunto que não cabe em um conceito
   existente), crie `references/<slug>.md` com o frontmatter completo, adicione links nos
   conceitos relacionados e registre a página nos dois `index.md`.
4. Atualize `log.md` com uma entrada na data (mais recente primeiro): `* **Ingest**: ...` ou
   `* **Update**: ...`. Rode `python3 scripts/okf_lint.py`.
5. Se um arquivo for renomeado, mantenha um stub `status: deprecated` no caminho antigo com
   `superseded_by`, para não quebrar links. Não reescreva história sem autorização.

### Query (responder usando o wiki)

1. Leia `index.md` / `references/index.md` antes de abrir documentos; escolha o conceito pelo
   `description` e abra só os relevantes.
2. Responda com links para os conceitos e, quando a pergunta exigir estado atual (branch,
   testes, números), verifique o checkout do projeto alvo — não responda de memória.
3. Se a resposta produzir uma síntese durável que não está no wiki, proponha/adicione um novo
   conceito ou seção com fonte e log; não deixe conhecimento só no chat.

### Lint (auditoria periódica)

1. Rode `python3 scripts/okf_lint.py` (ou `python3 -m pip install pyyaml` se o ambiente não
   tiver PyYAML). Ele valida frontmatter, `type`, campos de proveniência, links relativos,
   índices, log e o frontmatter da skill.
2. Faça a revisão semântica: existem afirmações contraditórias? conceitos sem fonte? páginas
   órfãs ou não linkadas? afirmações “estável” que na verdade são “não medido”? datas de
   verificação antigas depois de uma edição?
3. Corrija com commits pequenos; registre o lint no `log.md` se ele mudou conteúdo.

## Regras de escrita e segurança

- Idioma: pt-BR, termos técnicos em inglês quando forem o nome real. Frases diretas; uma
  afirmação vem com medida/fonte ou marcada como hipótese/não medido.
- Preserve o estilo “porquê, não só o quê”; não transforme o wiki em marketing.
- **Write gates**:
  - não commite ROMs, firmware, dumps, executáveis OEM, imagens de jogos, headers/trechos do
    SDK proprietário, tokens, senhas, chaves, IPs internos ou caminhos pessoais de máquina;
  - não copie código entre licenças incompatíveis; ao adicionar fato novo, prefira resumo e
    link à fonte em vez de colar blocos longos de terceiros;
  - mudança destrutiva (apagar conceito, renomear, mudar `status` para `deprecated`, alterar
    licença) exige pedido explícito ou revisão humana;
  - `verified` por `human:` só depois de leitura humana real.
- Não altere `SKILL.md` de forma que quebre o padrão Hermes: `description` ≤60 caracteres, uma
  frase terminada em ponto, `name` minúsculo com hífens; mantenha as seções
  `When to Use`/`Prerequisites`/`How to Run`/`Quick Reference`/`Procedure`/`Pitfalls`/
  `Verification`. Mantenha `SKILL.md` abaixo de 500 linhas; detalhe vai para `references/`.
- O repositório é público (MIT). Trate cada commit como publicável.

## Verificação antes de encerrar uma edição

```bash
python3 scripts/okf_lint.py
python3 -m unittest discover -s tests -v
# validador oficial OKF v0.3 (requer clonar open-knowledge-format/open-knowledge-format):
python3 /caminho/para/open-knowledge-format/skills/okf-generate/scripts/validate.py .
git diff --check
git status --short
```

O lint do repo é um **perfil** (mais estrito em campos e mais fraco que o oficial em algumas
regras); o CI roda os dois. W120 para arquivos de documentação/skill (`README.md`, `AGENTS.md`,
`CLAUDE.md`, `SKILL.md`, `NOTICE.md`, `CONTRIBUTING.md`) é esperado. O lint deve sair com
`0 errors` (warnings são revisáveis). Se o `index.md` mudou, confira que todos os conceitos
novos estão listados. Se um conceito mudou de forma significativa, atualize `generated.at` e
remova/atualize um `verified` que ficou mais antigo que a mudança (a revisão humana precisa
acontecer de novo).
