# Proveniência e avisos

Este repositório contém texto, comandos e ferramentas originais. Ele **não redistribui**
o SDK do Zeebo/BREW, a firmware, ROMs, binários OEM, imagens ou assets de jogos de terceiros.

## SDK e documentação proprietários

As referências de plataforma vêm em grande parte do **SDK do Zeebo / BREW 4.0.2** (headers,
API Reference OEM, Zeebo Developer Guide 0.97, Toolset com `elf2mod`/`cifc`) e de material
técnico proprietário da Zeebo/Qualcomm/TecToy. Eles foram usados como **referência de estudo**
para nomes de API, ABI, formatos, limites e comportamento observado. Nenhum arquivo, header
ou trecho substancial desses materiais é incluído neste repositório.

“Zeebo”, “BREW”, “Qualcomm”, “TecToy” e nomes correlatos pertencem aos seus respectivos donos;
a menção aqui é nominativa/descritiva. A licença MIT deste repositório **não se estende** a
material proprietário de terceiros: quem for usar o SDK ou reimplementar as APIs deve obter os
materiais originais sob seus próprios termos. Isto não é parecer jurídico; em dúvida, consulte
os termos do SDK/ferramenta.

## Projetos open source estudados

Os fatos e receitas também foram destilados de projetos abertos citados em `sources`, entre
eles:

- **Zeebx / zeebx-core** — GPL-2.0-or-later;
- **Zeebulator** — GPLv3 (base de marcelotanisho);
- **Zeemu** — GPL-3.0;
- **curupira** — MIT;
- **ZSDK** — sem arquivo de licença no checkout estudado;
- **Infuse** — fechado, usado apenas como oráculo comportamental black-box.

Nenhum código-fonte desses projetos foi copiado para este repositório; o que há é resumo de
comportamento, API, formato e medições próprias, com a origem registrada nos campos `sources`.
Se algum trecho de código de terceiro for incorporado no futuro, ele deve manter a licença e
os avisos originais, e só entrar se isso for compatível com a licença e o uso pretendidos.
Comandos e flags aqui são receitas técnicas; confira os termos das ferramentas que você usa.

## Licença deste repositório

A licença [MIT](LICENSE) cobre apenas o texto, a organização e os scripts originais deste
repositório. Ela não concede direitos sobre SDK, firmware, marcas ou bens de terceiros, nem
implica endosso da Zeebo/TecToy/Qualcomm ou dos autores dos projetos open source citados.

## Medições próprias

Capturas de dispositivos físicos, medições de memória/áudio/frames e observações de execução
foram feitas localmente e são citadas como escopo (`scope:`) quando não há URL pública. Elas
não incluem dados pessoais, chaves ou dumps proprietários.
