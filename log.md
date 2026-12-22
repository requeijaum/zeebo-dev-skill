# Log de mudanças

## 2026-12-22

* **Audit**: adicionado `NOTICE.md` explicitando que o SDK/documentação proprietários do
  Zeebo/BREW são referência de estudo (sem redistribuição) e que a MIT cobre apenas o conteúdo
  e os scripts originais, separando-os dos projetos open source citados.
* **Audit**: revisão contra o validador oficial OKF v0.3, o padrão de skills do Hermes e as
  fontes primárias; corrigidos atores inválidos em `sources[].author`, autoria
  `hermes-agent/deepseek-flash`, descrições dos índices iguais às dos conceitos e adicionadas
  as seções de ZSDK/Lua e de hand-port SH-4 (CNK) que faltavam.
* **Update**: Convertido o repositório para OKF v0.3 (frontmatter `type`/`sources`/`generated`,
  links cruzados entre conceitos, `index.md` na raiz e em `references/`, `log.md`, `AGENTS.md`,
  `CLAUDE.md` e validador `scripts/okf_lint.py`).
* **Update**: `SKILL.md` alinhado ao padrão de skill do Hermes Agent (descrição ≤60 caracteres,
  `version`/`author`/`platforms`/`metadata.hermes`, seções `When to Use`, `Prerequisites`,
  `How to Run`, `Quick Reference`, `Procedure`, `Pitfalls`, `Verification`).

## 2026-12-21

* **Creation**: Criada a skill `zeebo-dev` com `SKILL.md`, `README.md`, `LICENSE` e oito
  referências em `references/`, condensando experiência de emulação HLE/LLE, toolchain BREW,
  ports nativos, áudio/vídeo/assets, HID, RE e disciplina de evidência.
