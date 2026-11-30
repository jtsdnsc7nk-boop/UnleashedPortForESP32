<p align="center">
  <img src="assets/logo.svg" alt="k0zer0 Unleashed32" width="820">
</p>

<p align="center">
  <b>Flipper Zero Unleashed firmware, ported to the LilyGo T-Embed CC1101 (ESP32-S3).</b><br>
  Sub-GHz · NFC · Infrared · Bad USB · BLE · JS · qFlipper &amp; qUnleashed support
</p>

<p align="center">
  <a href="release/"><img alt="Version" src="https://img.shields.io/badge/version-0.2.0-ff3131?style=for-the-badge"></a>
  <img alt="Board" src="https://img.shields.io/badge/board-T--Embed%20CC1101-ff3131?style=for-the-badge">
  <img alt="Chip" src="https://img.shields.io/badge/chip-ESP32--S3-b33232?style=for-the-badge">
  <img alt="ESP-IDF" src="https://img.shields.io/badge/ESP--IDF-5.4.1-b33232?style=for-the-badge">
  <a href="LICENSE-GPL-3.0-Unleashed.txt"><img alt="Unleashed code GPL-3.0" src="https://img.shields.io/badge/Unleashed%20code-GPL--3.0-5c0d0d?style=for-the-badge"></a>
  <a href="https://discord.gg/AK7TA6CWjd"><img alt="Discord" src="https://img.shields.io/badge/Discord-join-5865F2?style=for-the-badge&amp;logo=discord&amp;logoColor=white"></a>
</p>

<p align="center">
  <a href="#-install">Install</a> ·
  <a href="#-features">Features</a> ·
  <a href="#-apps">Apps</a> ·
  <a href="#-sd-card">SD card</a> ·
  <a href="#-building">Building</a> ·
  <a href="#-community">Discord</a> ·
  <a href="#%EF%B8%8F-legal-use--read-this">Legal</a>
</p>

```text
  ██      ██    ██████    ██████████  ██████████  ████████      ██████
  ██    ██    ██      ██          ██  ██          ██      ██  ██      ██
  ██  ██      ██    ████        ██    ██          ██      ██  ██    ████
  ████        ██  ██  ██      ██      ████████    ████████    ██  ██  ██
  ██  ██      ████    ██    ██        ██          ██  ██      ████    ██
  ██    ██    ██      ██  ██          ██          ██    ██    ██      ██
  ██      ██    ██████    ██████████  ██████████  ██      ██    ██████
  ──────────  U N L E A S H E D 3 2  ·  T-EMBED CC1101 PORT  ──────────
```

> [!CAUTION]
> **Builds named "L15Dev" or "Bitwire" have been reported to contain malware and a backdoor.**
> Never flash them. Only use the files from [`release/`](release/) or the
> [Discord #releases channel](https://discord.gg/AK7TA6CWjd).

## 📥 Install

Everything you need is in [`release/`](release/) (check downloads against
[`release/SHA256SUMS.txt`](release/SHA256SUMS.txt)), and in **#releases** on
[Discord](https://discord.gg/AK7TA6CWjd).

| You have | Use | File |
|---|---|---|
| A new T-Embed (factory firmware or anything else) | **k0zer0 Installer** (Windows) | `unleashed-k0zer0-t_embed-0.2.0-installer.exe` |
| A T-Embed already running this port | **qFlipper** → *Install from file* | `unleashed-k0zer0-t_embed-0.2.0-qflipper.tgz` |
| Linux / macOS, or you like the terminal | **esptool** | `unleashed-k0zer0-t_embed-0.2.0-full.zip` / `-parts.zip` |

### 1️⃣ First install: k0zer0 Installer (Windows)

A new T-Embed (LilyGo factory firmware, or anything else) can't talk to qFlipper yet, so the
first install uses the installer app: `unleashed-k0zer0-t_embed-0.2.0-installer.exe`.

1. Download and run the `.exe` (no Python or drivers needed; Windows may show a SmartScreen
   warning for an unsigned app: *More info* > *Run anyway*).
2. Plug the T-Embed in with a USB-C **data** cable. The installer switches to the device screen by
   itself once it sees the T-Embed.
3. Click **INSTALL** and confirm. *Clean install* (on by default) erases the whole flash first;
   the SD card is not touched. It takes about a minute, then the T-Embed restarts into the port.

Not detected or "failed to connect"? Unplug the T-Embed, hold the **wheel button** pressed in (it
is the BOOT button), plug USB in, release it, and click INSTALL again. If qFlipper is open and
the T-Embed is in qFlipper mode, close qFlipper first (or *Disable qFlipper* in the device menu).

The installer only writes firmware built for the T-Embed CC1101, and it checks that the chip is
an ESP32-S3. *Install from file* in the installer takes a newer `*-parts.zip` or `*-full.bin`.

### 2️⃣ Updates: qFlipper (Install from file)

Once the port is installed, updates can go through qFlipper with
`unleashed-k0zer0-t_embed-0.2.0-qflipper.tgz`: put the device in qFlipper mode (desktop, rotate
left, *Enable qFlipper*), open qFlipper, click *Install from file* and pick the `.tgz`. The image
is written straight into the spare firmware slot while it uploads (about a minute), then the
T-Embed reboots into it and reconnects to qFlipper. The device only accepts images built for the
T-Embed CC1101. **This only works on a T-Embed that already runs this port**; use the installer
for the first install. The installer also works for updates.

### 🛠️ Manual flashing (any OS)

`unleashed-k0zer0-t_embed-0.2.0-full.zip` holds one image for offset `0x0`:
```
python -m pip install esptool
python -m esptool --chip esp32s3 -b 460800 write-flash 0x0 unleashed-k0zer0-t_embed-0.2.0-full.bin
```
or use any ESP web flasher with offset `0x0`. `unleashed-k0zer0-t_embed-0.2.0-parts.zip` holds the
bootloader, partition table, app and OTA data with `flash_args`; unzip and run
`python -m esptool --chip esp32s3 -b 460800 write-flash @flash_args`.

## ✨ Features

| | What you get on the T-Embed CC1101 |
|---|---|
| 📡 **Sub-GHz** | CC1101 RX/TX, Unleashed decoders and protocols, RAW record & edit, frequency analyzer. Rolling codes are **decode-only**. |
| 🪪 **NFC** | PN532 reader with the Unleashed NFC stack: MIFARE Classic / Plus SL3 / Ultralight AES, card parsers, key dictionaries |
| 🔴 **Infrared** | Learn, replay and universal remotes (TV, AC, audio, projectors, fans, LEDs) |
| ⌨️ **Bad USB & HID** | Ducky scripts over USB, keyboard layouts, BLE HID remotes, and a pack of [UberGuidoZ scripts](sdcard/badusb/UberGuidoZ/README.md) |
| 🔵 **Bluetooth** | BLE serial profiles for the Flipper mobile app, plus Bluetooth apps from the catalog |
| 🧩 **Apps** | Install apps from **qUnleashed** and the Flipper app catalog (ESP32 builds in `/ext/apps_esp32/`), JS scripting |
| 🖥️ **qFlipper** | Device info, file manager and firmware updates through *Install from file* |
| 🎨 **Unleashed UI** | Menu styles (grid, Macintosh, 3D), dolphin animations, asset packs |
| 🎵 **Music Player** | Plays `.fmf` ringtones/jingles over the T-Embed's speaker — piano-key visualizer, play/pause, volume and tempo |

See [PORTING.md](PORTING.md) for exactly what was ported from Unleashed, how it was adapted to the
ESP32 and what was left out (and why).

## 🧩 Apps

**Built in:** Sub-GHz and Sub-GHz Remote, NFC, Infrared, Bad USB, U2F, Bluetooth, WiFi tools,
JS Runner, Archive, Music Player, games (Doom, Wolf3D, Snake), and the settings and UI from
Unleashed.

**More apps:** install them from **qUnleashed** or the Flipper app catalog like on a real Flipper.
The device runs ESP32 builds of catalog apps from `/ext/apps_esp32/` on the SD card; they are
built with [`tools/unleashed_port/atp_autoport.py`](tools/unleashed_port/atp_autoport.py) (see
[PORTING.md](PORTING.md)). Apps whose only purpose is attacking other people's devices are not
ported; PORTING.md lists them and says why.

The base port's full per-app list is in [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md#apps).

## 💾 SD card

| Path | Used by |
|---|---|
| `/ext/Manifest` | Desktop (presence check) |
| `/ext/dolphin/` + `manifest.txt` | Idle animations |
| `/ext/asset_packs/<pack>/` | Custom desktop animation packs selected in Settings → Interface → Graphics → Asset Pack. The pack manifest may be in the pack root or its `Anims/` subfolder. |
| `/ext/apps_assets/fmtx/` | MP3 tracks required by the FMTX FAP. |
| `/ext/apps_assets/proto_pirate/` | ProtoPirate plugins, model database, and keystore data; keep with the updated ProtoPirate FAP. |
| `/ext/apps_assets/nfc/plugins/` | NFC protocol plugins (.fal) |
| `/ext/apps_data/nfc/plugins/` | NFC card-parser plugins (.fal) |
| `/ext/apps_data/js_app/plugins/` | JS module bindings (.fal), including the updated `js_badusb.fal` (replace the older file; other plugins are unchanged). |
| `/ext/apps_data/doom/doom1.wad` | Doom |
| `/ext/apps_data/music_player/` | Music Player's songs, incl. the bundled `Marble_Machine.fmf` demo |
| `/ext/badusb/` | Bad USB scripts + `assets/layouts/*.kl` |
| `/ext/badusb/UberGuidoZ/` | 28 hand-picked scripts from [UberGuidoZ's Flipper repo](https://github.com/UberGuidoZ/Flipper) (and two folders collected inside it), checked against this port ([list](sdcard/badusb/UberGuidoZ/README.md)) |
| `/ext/infrared/assets/` | Universal remote DBs (`tv.ir`, `ac.ir`, `audio.ir`, `projectors.ir`, `fans.ir`, `leds.ir`) |
| `/ext/nfc/assets/` | MIFARE & EMV dictionaries |
| `/ext/subghz/assets/` | SubGHz keystores + `dangerous_settings` |
| `/ext/u2f/assets/` | Updated U2F certificate/key pair; replace an older pair together (see [`sdcard/README.md`](sdcard/README.md)) |
| `/ext/wifi/<ssid>.txt` | Saved WiFi passwords |
| `/ext/wifi/deauth_all.cfg` | Deauth All scan settings |
| `/ext/wifi/buddy_<name>_<ssid>.pcap` | Mesh/Buddy handshake captures |
| `/ext/wifi/evil_portal/login_template/` | Custom captive-portal templates (no verify) |
| `/ext/wifi/evil_portal/router_template/` | Custom captive-portal templates (with WLAN verify) |

### SD card files included in this repository

The [`sdcard/`](sdcard/) directory mirrors the root of an SD card and keeps files that developers may need to copy or package with the firmware. Copy the contents of this directory to the card root; do not create an extra `sdcard/` directory on the card.

| Repository path | SD card path | Contents |
|---|---|---|
| [`sdcard/apps/`](sdcard/apps/) | `/apps/` | Prebuilt FAP packages included with this project. FAP source, where available, is kept under `applications_user/`. |
| [`sdcard/asset_packs/`](sdcard/asset_packs/) | `/asset_packs/` | 35 desktop animation packs from the supplied SD card; select them in Settings → Interface → Graphics → Asset Pack. |
| [`sdcard/u2f/assets/`](sdcard/u2f/assets/) | `/u2f/assets/` | Matching `cert.der` and `cert_key.u2f` files required by U2F. On first use, firmware imports and encrypts the certificate key; see the [U2F guide](applications/main/u2f/README.md). |

Format the card as FAT32. The base port's starter kit ([sdcard.zip](https://github.com/Sor3nt/Flipper-Zero-ESP32-Port/releases/latest/download/sdcard.zip)) plus the [`sdcard/`](sdcard/) folder of this repository give you all the databases and assets.

The repository-side SD card files, including the FAP binaries required on the card, are documented in [`sdcard/README.md`](sdcard/README.md).

## 🔧 Building

Release files: `python tools/unleashed_port/make_release.py`, then `py -3.13 tools/installer/build_installer.py` for the installer `.exe`.

### Prerequisites

- **[ESP-IDF v5.4.1](https://docs.espressif.com/projects/esp-idf/en/v5.4.1/esp32s3/get-started/)** (exact version required)
- ESP-IDF export script sourced (default: `~/esp/esp-idf/export.sh`)

### Build & Flash (Linux / macOS)

```bash
# T-Embed (auto-detects /dev/cu.usbmodem*)
./buildAndFlash_T-Embed.sh

# Build only
./buildAndFlash_T-Embed.sh --build-only

# Waveshare ESP32-C6
./buildAndFlash_Waveshare_c6_1.47.sh
./buildAndFlash_Waveshare_c6_1.9.sh

#DIY ESP32-S3
./build_diy.sh

# Fatal Core / FATALCORE BTW (ST25R3916 NFC over SPI)
./build.sh --board fatalcore --build-only

# Generic builder for the other boards: ./build.sh --board <name>
# supported: t_embed, esp32s3, fatalcore, paradoxt, waveshare_c6, waveshare_c6_1.9, waveshare_c6_1.47
./build.sh --board paradoxt
```

> The newer **ThorChimera, ThorMini, M5Stick S3 and Cardputer ADV** targets do not yet have a
> dedicated shell script — build them through `winbuild.py` (`python winbuild.py build --board <name>`).

### Build & Flash (Windows)

Use `winbuild.py` — a single CLI that wraps build, flash and serial-monitor steps for `cmd.exe` / PowerShell. Requires Python 3 and ESP-IDF v5.4.1 installed at `C:\Espressif\frameworks\esp-idf-v5.4.1` (or override via `ESP_IDF_DIR`).

```bat
:: One-time: install ESP-IDF python env
python winbuild.py setup

:: Verify the toolchain activates
python winbuild.py check

:: Build T-Embed CC1101 (default board)
python winbuild.py build

:: Build Waveshare ESP32-C6
python winbuild.py build --board waveshare_c6

:: Flash (port defaults to %ESPPORT% or COM14)
python winbuild.py flash --port COM14

:: Stream serial output for N seconds
python winbuild.py monitor --duration 30

:: Build + flash + monitor in one go
python winbuild.py all --port COM14
```

Boards: `t_embed` (default), `esp32s3`, `paradoxt`, `thorchimera`, `thormini`, `m5stick_s3`, `cardputer_adv`, `waveshare_c6` (or `waveshare_c6_1.9`), `waveshare_c6_1.47`. Override defaults with `ESP_IDF_DIR` and `ESPPORT` env vars. `monitor --reset` only works on USB-UART bridges, not on the ESP32-S3 native USB-Serial/JTAG — use `flash` or `all` to capture boot logs.

### Build a FAP

```bash
# Firmware must be built first (Linux/macOS)
./buildFap.sh applications/main/my_app
```

## 📚 Docs

| File | What's in it |
|---|---|
| [PORTING.md](PORTING.md) | What was ported from Unleashed, how, test results, what was skipped |
| [NOTICE-UNLEASHED.md](NOTICE-UNLEASHED.md) | Attribution for every Unleashed file used |
| [tools/installer/](tools/installer/) | Source of the k0zer0 Installer and its build script |
| [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md) | The original Flipper-Zero-ESP32-Port README (boards, full app list) |

## 🙏 Credits

- **[Unleashed firmware](https://github.com/DarkFlippers/unleashed-firmware)** by the DarkFlippers
  team and contributors (GPL-3.0), built on the **Flipper Zero firmware** by Flipper Devices.
- **[Flipper-Zero-ESP32-Port](https://github.com/Sor3nt/Flipper-Zero-ESP32-Port)** by Sor3nt and
  contributors: the ESP32 base this port is built on.
- **[UberGuidoZ](https://github.com/UberGuidoZ/Flipper)** and the script authors credited in
  [sdcard/badusb/UberGuidoZ](sdcard/badusb/UberGuidoZ/README.md) (GPL-3.0) for the Bad USB pack.
- **[xMasterX / all-the-plugins](https://github.com/xMasterX/all-the-plugins)** (GPL-3.0) for the
  Music Player app this port's Music Player is based on.
- **[esptool](https://github.com/espressif/esptool)** by Espressif (GPL-2.0-or-later), used by the
  installer.
- Port, installer and Unleashed integration: **k0zer0**.

Unleashed code in this repository is under the GPL-3.0
([LICENSE-GPL-3.0-Unleashed.txt](LICENSE-GPL-3.0-Unleashed.txt)); original headers and author
credits are kept. This project is not affiliated with Flipper Devices, DarkFlippers, LilyGo or
Espressif.

## 💬 Community

Questions, install help, bug reports and new builds: **[join the Discord](https://discord.gg/AK7TA6CWjd)**.

<p align="center">
  <a href="https://discord.gg/AK7TA6CWjd"><img alt="Join the Discord" src="https://img.shields.io/badge/Join%20the%20k0zer0%20Discord-5865F2?style=for-the-badge&amp;logo=discord&amp;logoColor=white"></a>
</p>

## ⚖️ LEGAL USE — READ THIS

- Only scan, transmit or test things you own or have permission to test.
- Sub-GHz transmitting is regulated: allowed frequencies, power and duty cycle depend on your region.
- Cloning rolling codes, key fobs, access cards or payment cards that aren't yours is illegal.
  Rolling-code protocols in this port are decode-only.
- WiFi deauth, handshake capture, Evil Portal and beacon spam against other people's networks are
  illegal.
- Jamming is illegal almost everywhere, and so is reading passports or payment cards you don't own.
- Laws vary by country; check yours.
- Legitimate uses: your own remotes, TV and AC, your own NFC tags and transit cards, controlling
  your own computer, hobby hardware, games and tools, authorized security testing.

<p align="center"><sub>k0zer0 Unleashed32 · made for the LilyGo T-Embed CC1101</sub></p>
