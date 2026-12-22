---
type: Reference
title: Áudio, vídeo e assets
description: "Codecs e IMedia, MIDI, GLES/ATITC, vídeo FMV e otimização de assets para a NAND de 1 GB."
tags: [zeebo, audio, video, gles, assets, optimization]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97, §9 and audio/video limits"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: audio/video implementation"
  - id: port-measurements
    resource: "scope: Zeebo ports audio/video/asset measurements (2026)"
    title: "Port measurements"
  - id: zeebo-wiki
    resource: https://github.com/requeijaum/zeebo-wiki
    title: "Zeebo platform wiki"
---

# Áudio, vídeo e assets

Limites de codec e áudio vêm do Developer Guide[^zeebo-developer-guide], do comportamento implementado no Zeebx[^zeebx-emu], de medições dos ports[^port-measurements] e das notas da wiki[^zeebo-wiki].

## 1. Áudio: o que o hardware e o HLE realmente tocam

### Limites do console

- Saída/mixer do Zeebo: **MIDI/wavetable** (72 vozes, tabela de 512 KiB, 44 kHz), **MP3**,
  **PCM**, **IMA ADPCM** (formato WAV tag `0x0011`), **CMX**, **QCELP**.
- O guia oficial (§9) permite **1 stream MIDI + até 4 `IMedia` codificados** de um mesmo tipo.
  Trate isso como orçamento de vozes/canais ao desenhar música + SFX + vozes.
- A firmware `1.1.2_APPS.bin` (QDSP-5) tem handlers nativos para `audio/mp3`
  (`AEECLSID_MEDIAMP3`), `audio/wav` (`PCM`/`IMA ADPCM`), `audio/aac` (`AEECLSID_MEDIAAAC`) e
  `AEECLSID_MEDIAPCM` (via `ISource`). **Não** há handler nativo de Ogg/Vorbis ou Opus.
- `zeebx` (Symphonia) decodifica MP3 CBR e VBR com tag Xing/Info, Ogg/Vorbis e WAV
  PCM/IMA ADPCM; não habilita AAC/QCP/MPEG-4. Logo um port que use Vorbis/Opus terá que
  decodificar por software no ARM11 e alimentar `MEDIAPCM` — funciona nos dois alvos, mas custa
  CPU (na ordem de 6–14% de um ARM11 para BGM estéreo, ~3% para voz mono; meça no seu caso).

### API e armadilhas de `IMedia`

- Classes usuais: `AEECLSID_MEDIAPCM`, `AEECLSID_MEDIAADPCM`, `AEECLSID_MEDIAMIDI`,
  `AEECLSID_MEDIAMP3`, `AEECLSID_MEDIAAAC`.
- `IMEDIA_SetMediaData` com `AEEMediaData{ MMD_BUFFER | MMD_FILE_NAME, ... }`; para `MMD_BUFFER`
  mantenha o buffer vivo até `Stop`/`Release`.
- **Sucesso de `SetMediaData`/`Play` não é som.** Capture WAV (`--dump-audio`) e compare com
  decodificação no host (energia, forma de onda, duração, loop); para áudio de jogo, verifique
  que a tabela de sons do próprio jogo chega ao pedido certo.
- Concorrência: capture cada fonte sozinha e juntas na mesma duração/entrada; alinhe e compare
  o resíduo. Dois `Play` bem-sucedidos ou RMS agregado não provam que ambas contribuem.
- `MM_STATUS_DONE` pode chegar com `nCmd == MM_CMD_SETMEDIAPARM` (mudança de volume/pan), **não
  é fim de música**. Filtre por `nCmd == MM_CMD_PLAY`; incremente geração antes de Stop/
  preempção e ignore DONE/ABORT de geração anterior; libere o clipe pelo caminho do applet
  (timer/evento), não dentro do callback.
- `MMD_FILE_NAME` tem comportamento diferente entre classes/paths; sucesso pode ser silêncio.
  Se MP3 por arquivo estiver mudo no HLE, tente `AEECLSID_MEDIAMP3` com `MMD_BUFFER` lido via
  `IFile`.
- Arquivo dentro de PAK: prove a cadeia inteira `PAK/IFile → buffer → MMD_BUFFER → IMedia`;
  um probe com arquivo solto não valida o leitor de PAK.

### MIDI e wavetable

- O timbre exato do Zeebo vem da wavetable de 512 KiB do firmware; um SoundFont substituto
  (ex.: rustysynth no Zeebx) mitiga, mas pode soar diferente do console. Diga “substituto” no
  relatório, não “idêntico”.
- Se o emulador/render MIDI ficar no mesmo thread do frame, música longa/stall de síntese vira
  engasgo de áudio e de vídeo. Offload de síntese para thread/queue é uma otimização válida;
  cuidado com fila FIFO, cancelamento de Stop e DONE virtual que podem cortar ou atrasar o fim
  (são pendências conhecidas de implementações recentes — valide com captura, não presuma).
- Ao gerar/editar música em port: preserve marcas de loop (intro + loop body separados) para
  não duplicar ~45% do corpo em MP3; reencode com cuidado (bitrates muito baixos produzem
  chiado em pratos; 128–160 kbps CBR ou VBR ~144k costumam ser o ponto de equilíbrio).

### Prova de áudio mínima

1. Sonda M0 separada com PCM, IMA ADPCM e MIDI conhecidos, via SDK oficial.
2. Capture com `--dump-audio`; grave WAV no host.
3. Compare duração/energia/forma de onda com um decodificador de referência (ffmpeg/sox);
   para loop, compare trechos cruzando o período esperado.
4. Só então plugue o mixer/engine do jogo; valide a chamada real do jogo (tabela →
   `IMedia`) e não apenas a sonda.

## 2. Vídeo e GLES

- Framebuffer **640×480 RGB565**; saída composta PAL-M/NTSC; 2D via `IDisplay`/`IGraphics`/
  `IBitmap`; 3D via **OpenGL ES 1.0+** com extensões BREW (EGL sobre `IDisplay`/`IBitmap`).
- Boa parte dos jogos usa **`GLfixed`**. Uma implementação que só converte para float pode
  gerar geometria torta por arredondamento; respeite a semântica fixed-point.
- Extensões relevantes: **ATITC** (textura comprimida), matrix palette, point sprites,
  `glDrawTexOES`/`GL_OES_draw_texture`.
- **ATITC**: header flags `1` = RGB → `GL_COMPRESSED_RGB_ATI_TC` (`0x8C92`), `2` = RGBA →
  `0x8C93`; rejeite arquivos tiled; valide `dataOffset` e tamanho antes de decodificar.
- **Alinhamento de upload**: `GL_UNPACK_ALIGNMENT` padrão 4 estraga/desloca `Alpha8`/`RGB888`
  se o pitch não for múltiplo; use 1 para esses casos. Drene `glGetError` antes de checar
  erro, não confie em extensão anunciada como prova de performance.
- `glDrawTexOES` é uma chamada por sprite; um `SpriteBatch2D` que junta N quads num draw call
  pode ser mais rápido em CPU, mas só troque com medição no hardware (o custo de submissão no
  Adreno 130/MDP não é igual ao do host).
- No Zeebx, o rasterizador de software GLES 1.1 reproduz o pipeline no host; no console real a
  GPU é Adreno 130. Performance de GPU/`gl*` no emulador **não** prediz o hardware.
- **Vídeo FMV** em ports (ex.: SA1): MPEG-1 Program Stream sem áudio (`ffmpeg -f mpeg
  -c:v mpeg1video -an`) mantendo o nome `.sfd` esperado; demux de pacotes `0xE0` direto e áudio
  separado (`mp3` no QDSP-5). `pl_mpeg` em ARM11 custa caro: 320×240 ≈ 28,5 ms/frame,
  256×192 ≈ 14 ms/frame em um port medido — meça o seu antes de fixar resolução.

## 3. Assets e distribuição no cartão/NAND

- NAND do console = **1 GB compartilhada** (firmware + jogos + saves + cache). Um port grande
  precisa caber com margem; perfis típicos (medidos em SA1) vão de “alta fidelidade ≤620 MiB”
  a “eNAND lite ≤230 MiB” conforme o alvo; defina orçamento explícito e margem.
- Nada de truques de CD-R do Dreamcast (setores dummy, TOC GD-ROM, `adxenc`) no pacote Zeebo:
  não há hardware ADX/GD-ROM e setor dummy desperdiça flash.
- Cadeia de build de pacote: staging separado → transformações → verificação no emulador →
  instalação. **Nunca** sobrescreva a origem in-place sem caminho de saída explícito; backup e
  compare hashes antes/depois.
- Substituições de assets (áudio, vídeo, texturas) precisam de **stub/hook correspondente**:
  não apague `.adx`/`.afs`/`.mlt`/`.prs`/programas SH-4 sem registrar o hook que devolve o
  arquivo virtual (`zgdfs`/`zADXF_LoadPartition`/overlay) e sem validar que o jogo pede por
  ele. Remover arquivo não referenciado é diferente de remover arquivo cujo open falha e o
  jogo reinicia.
- Texturas do port Zeebo: formatos ATITC/PALETTE4-8/16bpp conforme o motor; se houver
  tradução de textura (ex.: PVR/DC → ATITC/palette), valide visualmente em cenas específicas,
  não só o total de bytes.
- Otimização de tamanho é **não destrutiva** por padrão: perfil/config, staging, reencode de
  BGM/voz/SFX/vídeo, deduplicação de waves, remoção de sobras não referenciadas. Toda economia
  entra com orçamento, arquivo gerado/hash e gate de verificação.
- Verifique com números: tamanho total e por pasta, pico de heap no jogo, tempo de carga de
  fase, taxa de quadros; e capture um trecho do jogo real (não só o menu) depois da mudança.
- `zeebx` lê arquivos por diretório do módulo mas rejeita symlink; para arquivos grandes use
  hard link ou caminho real. Para instalar/rodar com cartões, o VFS mapeia `fs:/card0`/drives
  conforme opções do projeto; teste no frontend alvo.

## 4. Formatos e compressão de assets

- `.qxt/.qxm/.qxa` (QXEngine): textura/modelo/animação; o QXEngine é uma lib ARM que roda no
  JIT desde que as APIs BREW existam.
- `.bar/.brf`: recursos BREW; strings/bitmaps/i18n por idioma.
- `.ggz`: assets comprimidos usados em títulos; há unpackers abertos (ex. `ggzbrewtools`,
  `ggzupk.py`). Confira o formato real antes de confiar em tabela de offsets.
- Formatos proprietários de áudio/vídeo de ports (`.zva`, `.zsf`, `.zsf`/`.ztx`, PVR, `.sfd`)
  são **específicos de cada port/jogo**. Estude a tabela e o loader do jogo alvo; não importe
  o formato do port vizinho só porque é Sonic.

## 5. Checklist de evidência para áudio/vídeo/assets

- [ ] WAV capturado e comparado no host (forma de onda/energia/duração/loop), não só
      retorno de API.
- [ ] Pelo menos dois frames de jogo real (não só menu) e um log correlacionado.
- [ ] Se trocou asset: arquivo de origem preservado, staging explícito, hash antes/depois,
      gate do projeto verde.
- [ ] Se afirma performance: número de ms/frame, FPS ou tempo de carga medido no alvo da
      afirmação (zeebx ≠ console; CPU ≠ GPU).
- [ ] Lacunas explícitas: codec não testado no hardware, QDSP vs software, GPU Adreno vs
      rasterizador, tamanho do pacote final e margem na NAND.

## Relacionados

- [Plataforma](platform.md) — limites de áudio, GPU, memória e NAND.
- [Ports nativos](native-ports.md) — como as sondas de áudio entram no port.
- [Evidência e proveniência](testing-provenance.md) — como provar som/vídeo e rotular HLE.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97, §9 (áudio) e seções de vídeo/GLES.
[^zeebx-emu]: ZeebxTeam/zeebx-emu — implementação de áudio/vídeo e GLES.
[^port-measurements]: Medições de áudio, vídeo e assets dos ports (2026).
[^zeebo-wiki]: requeijaum/zeebo-wiki — notas de plataforma e GLES.
