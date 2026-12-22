---
type: Reference
title: Controles USB HID do Zeebo
description: "IHID, hid_devices.cfg, VID/PID dos controles oficiais, Dragon/Z-Pad no Linux e Boomerang real."
tags: [zeebo, hid, input, controllers, dragon, zpad, boomerang]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T00:41:07Z" }
sources:
  - id: zeebo-developer-guide
    resource: "scope: Zeebo Developer Guide 0.97, IHID and peripheral sections"
    title: "Zeebo Developer Guide 0.97"
  - id: zeebx-emu
    resource: https://github.com/ZeebxTeam/zeebx-emu
    title: "Zeebx emulator: input and HID"
  - id: hid-devices-cfg
    resource: https://www.tripleoxygen.net/files/devices/zeebo/content/hid_devices.original.cfg
    title: "Original Zeebo hid_devices.cfg"
  - id: capture-measurements
    resource: "scope: local evdev/SDL captures of Zeebo Dragon (1eaa:0135) and Boomerang receiver (15a2:0003)"
    title: "Device capture measurements"
---

# Controles USB HID do Zeebo

IHID e limites do hardware vêm do Developer Guide[^zeebo-developer-guide]; a configuração original é a `hid_devices.cfg`[^hid-devices-cfg]; as medições locais estão em `capture-measurements`[^capture-measurements] e o comportamento no Zeebx em `zeebx-emu`[^zeebx-emu].

## 1. Como o Zeebo vê os controles (guest)

- A entrada é `IHID` / `IHIDDevice` / `ISignal` (extensão BREW do Zeebo). Não é teclado de
  celular BREW, embora o mesmo app também receba `EVT_KEY`/AVK.
- `IHID::GetConnectedDevices(type, ...)` enumera; `IHID::GetDeviceInfo` devolve:
  `AEEHIDDeviceInfo { nDeviceType, wProductID, wVendorID, bBluetoothDevice }`.
- Tipos UID: joystick **`0x0106c3fd`**, teclado `0x0106c3fc`, mouse `0x0106c3fb`.
- Controles oficiais:

| Controle | VID | PID | Tipo | Observação |
|---|---|---|---|---|
| **Zeebo Dragon** (novo) | `0x1EAA` | `0x0135` | joystick `0x0106c3fd` | no Linux expõe `1eaa:0135`; nome do sistema pode aparecer como `My Power Usb Game Pad` |
| **Z-Pad** (original) | `0x1A5C` | `0x3033` | joystick `0x0106c3fd` | par esperado da tabela; captura física no host ainda não medida em todos os cenários |
| **Boomerang** (controle+girô) | `0x15A2` | `0x0003` | joystick | receptor real no Linux; precisa de ativação por output report |

- **O guest distingue Dragon de Z-Pad pelo VID/PID**, não por um descritor HID cru: ambos têm
  o mesmo tipo UID, mesmos UIDs de botões e eixos. Jogos que mudam fala/controle conforme o
  modelo (ex.: Boomerang Sports, Zeebo Extreme) consultam isso.
- No Zeebx, a escolha do modelo no guest (`Z-Pad`/`Dragon`/`Boomerang`) determina o VID/PID
  devolvido por `GetDeviceInfo`. O host físico é visto por VID/PID no PC, mas o emulador não
  auto-troca o modelo do guest pelo VID/PID físico (o usuário escolhe; confirme no checkout
  atual antes de afirmar o contrário).
- `AEEIID_IHIDRawDevice = 0x1088045` não foi achado nos SDKs/firmware em mãos; trate como não
  provado. `IHID::QueryInterface` do zeebx devolve o mesmo ponteiro para qualquer IID; uma
  sonda de interface crua “disponível” no emulador não prova nada — marque `p == device` como
  alias/stub.
- `GetConnectedDevices` com `type = 0` pode retornar 0 no zeebx; enumere pelo UID do joystick.
- `GetNextButtonEvent` vazio: o header/documentação diz `AEE_ENOMORE (47)`, o HLE testado
  respondeu `EFAILED (1)`. Trate **os dois** como “fila vazia” e mostre o código recebido em
  diagnóstico; não use um só como verdade.
- Estouro de buffer/uso após `Release`: cancele a `ISignal`/callback e não deixe o objeto ser
  destruído com eventos pendentes.
- Home/AVK: o botão físico HOME do pad tem UID próprio no `hid_devices.cfg`; no teclado, HOME
  é `AVK_CLR`. O `start` do pad chega ao app como `AVK_ZB_CONFIRM 0xe064`, não `AVK_SELECT`.
- Jogo comercial abre IHID por si; homebrew não “injeta” input nele. O que você testa com
  `--keys` é o caminho de pad do applet, não o jogo comercial.

## 2. `hid_devices.cfg` da firmware

Arquivo de configuração mapeia VID:PID para UIDs de botões/eixos (formato conhecido):

```
VID:0x1234:PID:0x5678
BUTTON:1:UID
...
BUTTON:12:UID
AXIS:X:UID
AXIS:Y:UID
AXIS:Z:UID
AXIS:RZ:UID
[INVERT:...]
[RUMBLE:...]
```

- Não há linha de hat nem comando de inicialização. Hats/valores digitais chegam como botões
  conforme o driver genérico/descritor do controle; confirme o comportamento no aparelho.
- O firmware tem driver HID genérico (strings `HID_GEN ATTACH` em `1.1.2_APPS.bin`), lê o report
  descriptor e entrega relatórios. `hid_devices.cfg` pode ser copiado do SD para memória interna
  (ZeeUtils) em console desbloqueado.
- **Nunca substitua o arquivo inteiro**: preserve as entradas dos controles oficiais e faça
  merge. Cópias de SDK/rootfs de emulador não são confirmação do console.
- Referências: cfg do simulador (Xbox 360, Zeebo pads), rootfs do Zeemu (adiciona DualShock 4),
  cfg original do console publicada no tripleoxygen (inclui linha `RUMBLE` do Boomerang).
- Controles que exigem init (DS3 feature report `0xF4`, Switch Pro handshake USB) ou classe
  vendor (Xbox 360/One) **não** entram pela rota `hid_devices.cfg`; precisariam de acesso HID
  cru no app (não provado) ou de uma ponte USB.
- USB4Maple (RP2040) e autoconfig do RetroArch não servem como tabela de VID:PID do Zeebo: o
  adaptador roda outra stack USB e os índices de botão do autoconfig pertencem ao driver do
  host.

## 3. Host Linux: capturar e mapear um controle

1. Identifique o aparelho exato: `lsusb`/`/sys/bus/hid/devices/...`, depois
   `usbhid-dump -m vid:pid` e `lsusb -v -d vid:pid` para o descritor. Se libusb bloquear, leia
   `/sys/bus/hid/devices/<...>/report_descriptor` e registre a origem.
2. Para ver botões/eixos ao vivo, leia `/dev/input/eventN` (evdev). Isto é a saída já
   decodificada pelo kernel, **não** o relatório USB cru. Em 64-bit, `input_event` tem valor
   `i32` com sinal: `struct.Struct("@llHHi")`; parsear como unsigned transforma eixo negativo
   em número gigante.
3. Se um log mostra bytes de descriptor de configuração (`09 02 ...`) onde esperava report
   descriptor, o report descriptor real não foi coletado.
4. Registre cada tecla/analógico pressionado por nome (não confie só no nome do produto).

### Zeebo Dragon (`1eaa:0135`) no Linux — medido

No Linux o Dragon expõe 12 botões em `BTN_JOYSTICK..BTN_BASE6` (288–299), stick direito em
`ABS_Z`/`ABS_RZ` e D-pad em `ABS_HAT0X/Y`. O gilrs não tem entrada embutida para esse VID:PID
e o mapping default só conhece `BTN_SOUTH..`/`ABS_RX/RY`; botões e stick direito ficam mudos.
O Zeebx registra o mapping SDL antes de `GilrsBuilder::build()` e expõe `mapping_source`
(`SdlMappings` vs `Default`) em `zeebx controls`.

Mapping medido (botão físico → evdev → nome SDL/gilrs):

| Controle físico | evdev | SDL/gilrs |
|---|---|---|
| Botão 1 (baixo) | `BTN_JOYSTICK` 288 (b0) | `a` (South) |
| Botão 2 (esquerda) | `BTN_THUMB` 289 (b1) | `x` (West) |
| Botão 3 (cima) | `BTN_THUMB2` 290 (b2) | `y` (North) |
| Botão 4 (direita) | `BTN_TOP` 291 (b3) | `b` (East) |
| ZR | `BTN_TOP2` 292 (b4) | `rightshoulder` |
| ZL | `BTN_BASE` 294 (b6) | `leftshoulder` |
| HOME | `BTN_BASE4` 297 (b9) | `back` |
| clique stick esquerdo | `BTN_BASE5` 298 (b10) | `leftstick` |
| clique stick direito | `BTN_BASE6` 299 (b11) | `rightstick` |
| D-pad | `ABS_HAT0X/Y` | `dpup:h0.1, dpdown:h0.4, dpleft:h0.8, dpright:h0.2` |
| stick esquerdo | `ABS_X`, `ABS_Y` | `leftx:a0, lefty:a1` |
| stick direito — eixos | `ABS_Z`, `ABS_RZ` | `rightx:a2, righty:a3` |
| `BTN_PINKIE` 293, `BTN_BASE2` 295, `BTN_BASE3` 296 | nunca dispararam na unidade testada | sem botão START visível |

String SDL medida:

```text
03000000aa1e00003501000010010000,Zeebo Dragon (1eaa:0135),a:b0,b:b3,x:b1,y:b2,back:b9,leftshoulder:b6,rightshoulder:b4,leftstick:b10,rightstick:b11,dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,leftx:a0,lefty:a1,rightx:a2,righty:a3,platform:Linux,
```

Migração: instalações antigas podiam salvar o nome do dispositivo como
`My Power Usb Game Pad`; ao carregar, esse nome deve virar o nome do mapping
`Zeebo Dragon (1eaa:0135)` sem tocar em seleções do Boomerang. O app `zeebx controls` deve
imprimir sistema, VID:PID e fonte do mapping para que falha de mapping seja visível.

### Boomerang receptor (`15a2:0003`) — medido no Linux

- Relatório HID cru tem 10 bytes a ~125 Hz. **Sem o relatório de ativação**, bytes 0–6 ficam
  estáticos `7f 7f 7f 7f 0b 7f 7f`; byte 7 é contador de 8 bits (~0,8 s por 100 relatórios),
  byte 8 low nibble é o hat e high nibble botões 1–4, byte 9 botões 5–12. O evdev do Linux
  espelha só hat/botões nesse estado e não expõe acelerômetro.
- A cfg oficial do console define um output report de 7 bytes via
  `RUMBLE:F3000000000000:RRRRLLLL000000`. O trace do Zeebo Sports Queimada mostra
  `IHIDDevice::Rumble(this, 0x300, 0x7800)`; o relatório que ativa é
  `00 78 00 03 00 00 00` (RRRR=`0x7800` LE em bytes 0–1, LLLL=`0x0300` LE em bytes 2–3, três
  zeros). Ele *latcha*: uma escrita ativa o streaming do acelerômetro.
- **Quirk do Linux**: o receptor tem output report sem Report ID e sem endpoint OUT; o hidraw
  cai em `raw_request` tratando `buf[0]` como Report ID. Escrever 7 bytes `00 78 ...` emite
  `SET_REPORT wValue=0x0278` (Report ID 0x78), costuma dar timeout e `written: 7` engana.
  Escreva **8 bytes com Report ID 0 na frente**: `00 00 78 00 03 00 00 00`; emite
  `wValue=0x0200` e retorna `written: 8`.
- Leitor no Linux/zeebx: abra hidraw `O_NONBLOCK` e retry em `WouldBlock`/`Interrupted` tanto
  na escrita de ativação de 8 bytes quanto nas leituras. Escrita bloqueante num receptor sem
  endpoint OUT pode travar com nó aberto e `with_accelerometer=false`. Não auto-selecione o
  receptor na GUI: a escolha (checkbox/lista) é a autoridade, e quando desligado o fallback
  Wii Remote continua intacto. A regra udev deve cobrir `SUBSYSTEM=="hidraw"` para
  `15a2:0003` com `TAG+="uaccess"`; `udevadm trigger --subsystem-match=hidraw --action=change`.
  O leitor pode tentar de novo a cada segundo sem replug.
- Relatório ativado: byte 0 = accel X, 1 = Y, 2 = Z (centro `0x80`; ~**45,3 counts/g** medido;
  os campos do pacote do Zeebx usam 60 unidades/g, então divida/multiplique na conversão).
  Byte 3 = botões em lógica invertida (`0xff` solto; ex.: `0xfd` = botão 2 pressionado); byte 4
  = metadado de player/tipo; bytes 5–6 = metadados dependentes do tipo; byte 7 = contador de
  8 bits; byte 8 = hat + botões 1–4; byte 9 = botões 5–12. Após ativar, o evdev emite milhares
  de eventos em AXIS 0..5 e ABS_MISC 40, e os bytes 0–6 variam.
- Escala e filtro medidos: 60 unidades/g no pacote deixava a gravidade em ~0,77 g e o steering
  curto; divida por 45,3 counts/g e mantenha 60 no pacote do jogo. Para jitter, use
  `MotionFilter` (alpha 0,35 + histerese de saída 0,02 g por eixo); o aviso de calibração
  também precisa de histerese (0,05 g para entrar, 0,09 g para sair). Em saves legados de
  calibração real (escala ~0,77), trate com a escala antiga 60/45,3, exceto na identidade.
  Eixos marcados: centro da direção ≈ (114,169,136); esquerda ≈ (166,145,137); direita ≈
  (81,115,141); frente ≈ (128,121,173); trás ≈ (126,124,88); mesa ≈ (127,131,174). Pitch mistura
  Y/Z com X quase constante; roll mistura X/Y com Z quase constante.
- **Valide ativação a frio**: um receptor já ativado continua streamando após falha; desligue e
  ligue a autorização USB (`echo 0`/`echo 1` em
  `/sys/bus/usb/devices/<porta>/authorized` com permissão) ou replugue, e confirme que o
  binário é o recém-compilado. `accelerometer: not yet` seguido de “no real Boomerang receiver”
  é a assinatura de escrita bloqueante, não de aparelho morto.
- Permissão: entradas `/dev/hidraw` são root-only sem regra udev; o leitor deve reportar
  `permission_denied` e o frontend oferecer o desbloqueio, não fingir que o dispositivo sumiu.

## 4. Teste no Zeebx

- `zeebx controls` lista dispositivos do host, sistema/VID:PID e fonte do mapping; use para
  confirmar se o controle físico foi reconhecido e se o mapping certo está ativo.
- `--keys=ms:botão[:duração]` injeta no **pad**; `--key-names=ms:nome` injeta `EVT_KEY` do
  teclado BREW (`select`, `right`, `clr`, `confirma`). São caminhos diferentes.
- Para sonda IHID de homebrew: crie via `AEEUID_HID_Joystick_Device`, faça polling sem bloquear,
  mostre o código de retorno no video/serial; verifique `GetConnectedDevices` por tipo e não
  confie em `QueryInterface` do emulador.
- Captura visual/serial: `--dump-surfaces=DIR`/`--dump`/`--shots`, `--serial=PATH`; o teste de
  botão precisa mostrar mudança visível **e** o nome do botão certo (não só “pressionou”).
- O emulador pode ter mapping SDL injetado por variável de ambiente em builds antigos; no
  checkout atual o Dragon já entra pelo código. Se algo não responder, separe: (a) host viu o
  dispositivo? (b) o mapping existe/fonte? (c) o applet lê `IHID`? (d) o jogo comercial lê o
  seu próprio IHID? — cada etapa tem evidência diferente.

## 5. Lacunas conhecidas

- Z-Pad físico (`1a5c:3033`) no host Linux: par VID/PID esperado pela tabela, mas captura
  completa de evdev/mapping como a do Dragon ainda não está registrada aqui.
- Rumble: unidade Dragon capturada não expôs `EV_FF`; não prometa force feedback.
- Dois controles simultâneos, backends Windows/macOS, Bluetooth do console: não medidos neste
  material.
- `AEEIID_IHIDRawDevice` e acesso raw HID por app no console: não provados.

## Relacionados

- [Plataforma](platform.md) — `IHID`/`IHIDDevice` no modelo BREW.
- [Ports nativos](native-ports.md) — input de jogo, `EVT_KEY` vs pad e suspend/resume.
- [Evidência e proveniência](testing-provenance.md) — como registrar capturas e o que é HLE.
- [Índice de referências](index.md) — catálogo OKF desta pasta.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 — IHID/IHIDDevice e periféricos.
[^hid-devices-cfg]: Configuração original de hid_devices.cfg publicada em tripleoxygen.
[^capture-measurements]: Capturas locais de evdev/SDL do Dragon (1eaa:0135) e do receptor Boomerang (15a2:0003).
[^zeebx-emu]: ZeebxTeam/zeebx-emu — implementação de input/HID.
