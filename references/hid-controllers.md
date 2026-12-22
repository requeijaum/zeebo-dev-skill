---
type: Reference
title: Zeebo USB HID Controllers
description: "IHID, hid_devices.cfg, official controller VID/PIDs, Dragon/Z-Pad on Linux, and the real Boomerang."
tags: [zeebo, hid, input, controllers, dragon, zpad, boomerang]
status: draft
generated: { by: "hermes-agent/deepseek-flash", at: "2026-12-22T01:02:31Z" }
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

# Zeebo USB HID Controllers

IHID and hardware limits come from the Developer Guide[^zeebo-developer-guide]; the original configuration is `hid_devices.cfg`[^hid-devices-cfg]; local measurements are in `capture-measurements`[^capture-measurements] and Zeebx behavior is in `zeebx-emu`[^zeebx-emu].

## 1. How the Zeebo sees controllers (guest)

- Input is `IHID` / `IHIDDevice` / `ISignal` (a Zeebo BREW extension). It is not a BREW
  phone keypad, although the same app also receives `EVT_KEY`/AVK.
- `IHID::GetConnectedDevices(type, ...)` enumerates; `IHID::GetDeviceInfo` returns:
  `AEEHIDDeviceInfo { nDeviceType, wProductID, wVendorID, bBluetoothDevice }`.
- UID types: joystick **`0x0106c3fd`**, keyboard `0x0106c3fc`, mouse `0x0106c3fb`.
- Official controllers:

| Controller | VID | PID | Type | Notes |
|---|---|---|---|---|
| **Zeebo Dragon** (new) | `0x1EAA` | `0x0135` | joystick `0x0106c3fd` | on Linux exposes `1eaa:0135`; the system name may show as `My Power Usb Game Pad` |
| **Z-Pad** (original) | `0x1A5C` | `0x3033` | joystick `0x0106c3fd` | pair expected from the table; physical capture on the host not yet measured in all scenarios |
| **Boomerang** (controller+gyro) | `0x15A2` | `0x0003` | joystick | real receiver on Linux; needs activation by output report |

- **The guest tells Dragon from Z-Pad by VID/PID**, not by a raw HID descriptor: both have
  the same UID type, same button and axis UIDs. Games that change speech/controls depending on
  the model (e.g. Boomerang Sports, Zeebo Extreme) query this.
- In Zeebx, the model chosen in the guest (`Z-Pad`/`Dragon`/`Boomerang`) determines the VID/PID
  returned by `GetDeviceInfo`. The physical host is seen by VID/PID on the PC, but the emulator does not
  auto-switch the guest model from the physical VID/PID (the user chooses; confirm in the current
  checkout before claiming otherwise).
- `AEEIID_IHIDRawDevice = 0x1088045` was not found in the SDKs/firmware at hand; treat it as not
  proven. Zeebx's `IHID::QueryInterface` returns the same pointer for any IID; a "available" raw-interface
  probe in the emulator proves nothing — flag `p == device` as alias/stub.
- `GetConnectedDevices` with `type = 0` may return 0 in zeebx; enumerate by the joystick UID.
- Empty `GetNextButtonEvent`: the header/documentation says `AEE_ENOMORE (47)`, the tested HLE
  answered `EFAILED (1)`. Treat **both** as "queue empty" and show the received code in
  diagnostics; do not take either one alone as truth.
- Buffer overflow/use after `Release`: cancel the `ISignal`/callback and do not let the object be
  destroyed with pending events.
- Home/AVK: the pad's physical HOME button has its own UID in `hid_devices.cfg`; on the keyboard, HOME
  is `AVK_CLR`. The pad's `start` reaches the app as `AVK_ZB_CONFIRM 0xe064`, not `AVK_SELECT`.
- A commercial game opens IHID by itself; homebrew does not "inject" input into it. What you test with
  `--keys` is the applet's pad path, not the commercial game.

## 2. Firmware `hid_devices.cfg`

The configuration file maps VID:PID to button/axis UIDs (known format):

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

- There is no hat line and no init command. Hats/digital values arrive as buttons
  according to the generic driver/the controller's descriptor; confirm the behavior on the device.
- The firmware has a generic HID driver (`HID_GEN ATTACH` strings in `1.1.2_APPS.bin`), reads the report
  descriptor and delivers reports. `hid_devices.cfg` can be copied from the SD card to internal memory
  (ZeeUtils) on an unlocked console.
- **Never replace the whole file**: preserve the entries for the official controllers and
  merge. SDK/emulator rootfs copies are not confirmation from the console.
- References: simulator cfg (Xbox 360, Zeebo pads), Zeemu rootfs (adds DualShock 4),
  original console cfg published on tripleoxygen (includes the Boomerang `RUMBLE` line).
- Controllers that require init (DS3 feature report `0xF4`, Switch Pro USB handshake) or a vendor
  class (Xbox 360/One) do **not** go through the `hid_devices.cfg` route; they would need raw HID
  access in the app (not proven) or a USB bridge.
- USB4Maple (RP2040) and RetroArch autoconfig do not work as a Zeebo VID:PID table: the
  adapter runs a different USB stack and autoconfig button indices belong to the host
  driver.

## 3. Linux host: capturing and mapping a controller

1. Identify the exact device: `lsusb`/`/sys/bus/hid/devices/...`, then
   `usbhid-dump -m vid:pid` and `lsusb -v -d vid:pid` for the descriptor. If libusb blocks, read
   `/sys/bus/hid/devices/<...>/report_descriptor` and record the source.
2. To see buttons/axes live, read `/dev/input/eventN` (evdev). This is output already
   decoded by the kernel, **not** the raw USB report. On 64-bit, `input_event` has a signed
   `i32` value: `struct.Struct("@llHHi")`; parsing as unsigned turns a negative axis
   into a giant number.
3. If a log shows configuration descriptor bytes (`09 02 ...`) where you expected a report
   descriptor, the real report descriptor was not collected.
4. Record each key/analog pressed by name (do not rely only on the product name).

### Zeebo Dragon (`1eaa:0135`) on Linux — measured

On Linux the Dragon exposes 12 buttons on `BTN_JOYSTICK..BTN_BASE6` (288–299), right stick on
`ABS_Z`/`ABS_RZ` and D-pad on `ABS_HAT0X/Y`. gilrs has no built-in entry for this VID:PID
and the default mapping only knows `BTN_SOUTH..`/`ABS_RX/RY`; buttons and right stick stay silent.
Zeebx registers the SDL mapping before `GilrsBuilder::build()` and exposes `mapping_source`
(`SdlMappings` vs `Default`) in `zeebx controls`.

Measured mapping (physical button → evdev → SDL/gilrs name):

| Physical control | evdev | SDL/gilrs |
|---|---|---|
| Button 1 (down) | `BTN_JOYSTICK` 288 (b0) | `a` (South) |
| Button 2 (left) | `BTN_THUMB` 289 (b1) | `x` (West) |
| Button 3 (up) | `BTN_THUMB2` 290 (b2) | `y` (North) |
| Button 4 (right) | `BTN_TOP` 291 (b3) | `b` (East) |
| ZR | `BTN_TOP2` 292 (b4) | `rightshoulder` |
| ZL | `BTN_BASE` 294 (b6) | `leftshoulder` |
| HOME | `BTN_BASE4` 297 (b9) | `back` |
| left stick click | `BTN_BASE5` 298 (b10) | `leftstick` |
| right stick click | `BTN_BASE6` 299 (b11) | `rightstick` |
| D-pad | `ABS_HAT0X/Y` | `dpup:h0.1, dpdown:h0.4, dpleft:h0.8, dpright:h0.2` |
| left stick | `ABS_X`, `ABS_Y` | `leftx:a0, lefty:a1` |
| right stick — axes | `ABS_Z`, `ABS_RZ` | `rightx:a2, righty:a3` |
| `BTN_PINKIE` 293, `BTN_BASE2` 295, `BTN_BASE3` 296 | never fired on the tested unit | no visible START button |

Measured SDL string:

```text
03000000aa1e00003501000010010000,Zeebo Dragon (1eaa:0135),a:b0,b:b3,x:b1,y:b2,back:b9,leftshoulder:b6,rightshoulder:b4,leftstick:b10,rightstick:b11,dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,leftx:a0,lefty:a1,rightx:a2,righty:a3,platform:Linux,
```

Migration: old installs could save the device name as
`My Power Usb Game Pad`; on load, that name must become the mapping name
`Zeebo Dragon (1eaa:0135)` without touching Boomerang selections. The `zeebx controls` app should
print system, VID:PID and mapping source so that a mapping failure is visible.

### Boomerang receiver (`15a2:0003`) — measured on Linux

- The raw HID report is 10 bytes at ~125 Hz. **Without the activation report**, bytes 0–6 stay
  static `7f 7f 7f 7f 0b 7f 7f`; byte 7 is an 8-bit counter (~0.8 s per 100 reports),
  byte 8 low nibble is the hat and high nibble buttons 1–4, byte 9 buttons 5–12. Linux evdev
  mirrors only hat/buttons in this state and does not expose the accelerometer.
- The console's official cfg defines a 7-byte output report via
  `RUMBLE:F3000000000000:RRRRLLLL000000`. The Zeebo Sports Queimada trace shows
  `IHIDDevice::Rumble(this, 0x300, 0x7800)`; the report that activates is
  `00 78 00 03 00 00 00` (RRRR=`0x7800` LE in bytes 0–1, LLLL=`0x0300` LE in bytes 2–3, three
  zeros). It *latches*: one write turns on accelerometer streaming.
- **Linux quirk**: the receiver has an output report with no Report ID and no OUT endpoint; hidraw
  falls back to `raw_request` treating `buf[0]` as the Report ID. Writing 7 bytes `00 78 ...` emits
  `SET_REPORT wValue=0x0278` (Report ID 0x78), usually times out, and `written: 7` is misleading.
  Write **8 bytes with Report ID 0 in front**: `00 00 78 00 03 00 00 00`; it emits
  `wValue=0x0200` and returns `written: 8`.
- Linux/zeebx reader: open hidraw `O_NONBLOCK` and retry on `WouldBlock`/`Interrupted` both
  on the 8-byte activation write and on reads. A blocking write to a receiver with no
  OUT endpoint can hang with the node open and `with_accelerometer=false`. Do not auto-select the
  receiver in the GUI: the choice (checkbox/list) is the authority, and when off the
  Wii Remote fallback stays intact. The udev rule must cover `SUBSYSTEM=="hidraw"` for
  `15a2:0003` with `TAG+="uaccess"`; `udevadm trigger --subsystem-match=hidraw --action=change`.
  The reader may retry every second without a replug.
- Activated report: byte 0 = accel X, 1 = Y, 2 = Z (center `0x80`; ~**45.3 counts/g** measured;
  Zeebx packet fields use 60 units/g, so divide/multiply in the conversion).
  Byte 3 = buttons in inverted logic (`0xff` released; e.g. `0xfd` = button 2 pressed); byte 4
  = player/type metadata; bytes 5–6 = type-dependent metadata; byte 7 = 8-bit counter;
  byte 8 = hat + buttons 1–4; byte 9 = buttons 5–12. After activation, evdev emits thousands
  of events on AXIS 0..5 and ABS_MISC 40, and bytes 0–6 vary.
- Measured scale and filter: 60 units/g in the packet left gravity at ~0.77 g and steering
  short; divide by 45.3 counts/g and keep 60 in the game packet. For jitter, use
  `MotionFilter` (alpha 0.35 + output hysteresis 0.02 g per axis); the calibration
  warning also needs hysteresis (0.05 g to enter, 0.09 g to leave). For legacy saves of
  real calibration (scale ~0.77), handle with the old scale 60/45.3, except in the identity.
  Marked axes: steering center ≈ (114,169,136); left ≈ (166,145,137); right ≈
  (81,115,141); forward ≈ (128,121,173); back ≈ (126,124,88); table ≈ (127,131,174). Pitch mixes
  Y/Z with nearly constant X; roll mixes X/Y with nearly constant Z.
- **Validate activation cold**: an already-activated receiver keeps streaming after a failure; turn the USB authorization
  off and on (`echo 0`/`echo 1` to
  `/sys/bus/usb/devices/<port>/authorized` with permission) or replug, and confirm that the
  binary is the freshly built one. `accelerometer: not yet` followed by "no real Boomerang receiver"
  is the signature of a blocking write, not of a dead device.
- Permission: `/dev/hidraw` entries are root-only without a udev rule; the reader must report
  `permission_denied` and the frontend offer the unlock, not pretend the device vanished.

## 4. Testing in Zeebx

- `zeebx controls` lists host devices, system/VID:PID and mapping source; use it to
  confirm whether the physical controller was recognized and whether the right mapping is active.
- `--keys=ms:button[:duration]` injects into the **pad**; `--key-names=ms:name` injects BREW keyboard
  `EVT_KEY` (`select`, `right`, `clr`, `confirma`). They are different paths.
- For a homebrew IHID probe: create via `AEEUID_HID_Joystick_Device`, poll without blocking,
  show the return code on video/serial; check `GetConnectedDevices` by type and do not
  trust the emulator's `QueryInterface`.
- Visual/serial capture: `--dump-surfaces=DIR`/`--dump`/`--shots`, `--serial=PATH`; the button
  test must show a visible change **and** the right button name (not just "pressed").
- The emulator may have the SDL mapping injected by an environment variable in old builds; in the
  current checkout the Dragon already comes in through code. If something does not respond, separate: (a) did the host see the
  device? (b) does the mapping exist/what is its source? (c) does the applet read `IHID`? (d) does the commercial game read
  its own IHID? — each step has different evidence.

## 5. Known gaps

- Physical Z-Pad (`1a5c:3033`) on a Linux host: VID/PID pair expected from the table, but a full
  evdev/mapping capture like the Dragon's is not yet recorded here.
- Rumble: the captured Dragon unit did not expose `EV_FF`; do not promise force feedback.
- Two simultaneous controllers, Windows/macOS backends, console Bluetooth: not measured in this
  material.
- `AEEIID_IHIDRawDevice` and per-app raw HID access on the console: not proven.

## Related

- [Platform](platform.md) — `IHID`/`IHIDDevice` in the BREW model.
- [Native ports](native-ports.md) — game input, `EVT_KEY` vs pad, and suspend/resume.
- [Evidence and provenance](testing-provenance.md) — how to record captures and what is HLE.
- [Reference index](index.md) — OKF catalog of this folder.

[^zeebo-developer-guide]: Zeebo Developer Guide 0.97 — IHID/IHIDDevice and peripherals.
[^hid-devices-cfg]: Original hid_devices.cfg configuration published on tripleoxygen.
[^capture-measurements]: Local evdev/SDL captures of the Dragon (1eaa:0135) and the Boomerang receiver (15a2:0003).
[^zeebx-emu]: ZeebxTeam/zeebx-emu — input/HID implementation.
