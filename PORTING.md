# Porting Unleashed content to the ESP32 port

This branch brings apps, protocols and databases from the
[Unleashed firmware](https://github.com/DarkFlippers/unleashed-firmware)
(GPLv3, snapshot `4c55ea7`, 2026-11-28) onto this ESP32-S3 port, targeting the
**LilyGo T-Embed CC1101**. Every item was checked against this port's HAL, not
copied blind. See `NOTICE-UNLEASHED.md` for attribution.

> **License note.** This repository has no top-level `LICENSE` file. It is a
> derivative of the GPLv3 Flipper Zero firmware, and the Unleashed code added
> here is GPLv3, so this branch is treated as GPLv3. Upstream should add a
> `LICENSE` file to make that explicit.

## Starting point

The port was already largely Unleashed-derived: 69 of Unleashed's 72 Sub-GHz
protocol sources, the Unleashed asset pack, universal IR remotes, NFC
dictionaries and most system apps were present. This work fills the gaps.

## What was ported

| Item | Kind | How it was adapted | Status |
|---|---|---|---|
| IR universal remote DBs (`ac`, `audio`, `projectors`, `tv`) | SD data | `tools/unleashed_port/merge_ir.py`: port file kept verbatim, Unleashed signals not already present appended (ac +33, audio +242, projectors +50, tv +32). `fans`/`leds` were already identical. | Done |
| Mifare Classic / Ultralight-C dictionaries | SD data | Appended keys the port lacked (+2195 / +2), port order unchanged, format validated. | Done |
| JS Runner examples | SD data | 17 scripts copied to `sdcard/apps/Scripts/js_examples` (they were in the source tree but never on SD). Took Unleashed's `gui.js`, which skips the 21 KB `math` module. | Done |
| Sub-GHz playlist example | SD data | `sdcard/subplaylist/example_playlist.txt`. | Done |
| NFC transit parsers SZPPK, SK, SEVPPK | `.fal` plugins | Read-only MIFARE Classic parsers + `mf_classic_parser_util.h` + `sz_id/sk_id/sev_id.nfc`. Built with the `FAP_SOURCES` override; `mf_classic_get_total_block_num` and `mf_classic_is_sector_read` exported. | `.fal` builds, 0 unresolved symbols |
| Sub-GHz decoders: Doorbell32, Keyfinder2, Nord Ice, Allstar Firefly, Telcoma Edge, Freezer, FAAC TM, Proteco | Firmware (`lib/subghz`) | Copied with Unleashed's shared `common.c/h` vtable helpers. No HAL calls beyond what the port has. Vtables use designated initializers, so the port's extra decoder slots (`get_generic`, `get_hash_data_long`, `get_string_brief`) default to NULL. Registered in `protocol_items.c/h`. | Builds clean, no warnings; in firmware |
| Sub-GHz decoders: Belkorn, Prastel | Firmware | Rolling-code protocols. **Ported decode-only** with `tools/unleashed_port/strip_encoder.py`, see below. | Builds clean; decode-only |
| Remote Analyzer (`@xMasterX`) | FAP | Upstream ships 3 `fal_embedded` plugins loaded via PluginManager; `buildFap.sh` has no `fal_embedded`, so all sources are linked into one `.fap` and `helpers/ra_plugin_loader.c` resolves the plugins from a static table. Scene code unchanged. CC1101 access (`cc1101_*` on `furi_hal_spi_bus_handle_subghz`) maps 1:1 to the port's driver. Local `subghz_protocol_decoder_base_get_type()` fallback (this port lacks Unleashed's `get_type` slot). 46 firmware symbols exported in `firmware_api.c`. | `remote_analyzer.fap` builds, 0 unresolved symbols |

### Decode-only protocols

Belkorn and Prastel are rolling-code remotes. Upstream, their encoders advance
the counter of a *captured* remote and re-transmit it, which is how a stranger's
gate or garage remote gets cloned. On this branch:

- the decoder, `Save` and `Load` are unchanged, so you can identify and log
  these remotes;
- the encoder functions, the counter-advance code and `create_data` are
  deleted, the encoder vtable is NULL and `SubGhzProtocolFlag_Send` is removed.
  The port's transmitter checks `encoder->alloc` and refuses to send, the same
  as for the TPMS and weather-station protocols.

This is deliberate, not an unfinished port. Don't re-add it.

## Build and test status

- ESP-IDF v5.4.1 (`git describe` = `v5.4.1`), T-Embed CC1101 target via
  `python winbuild.py build --board t_embed`: baseline and this branch both build.
- On-device: flashed over USB (bootloader, partitions, app, otadata all
  hash-verified). **Functional test on the device screen is still pending.**
- Windows build notes: ESP-IDF's `export.sh` refuses MSYS/Git Bash, so for
  `buildFap.sh` set `IDF_PATH` and put the xtensa toolchain `bin` on `PATH` by hand;
  `tools/fam/compile_icons.py` needs Pillow; `tools/add_symbol.py` needs
  `PYTHONUTF8=1` and writes CRLF on Windows (convert back to LF); it also emits
  data objects such as `gpio_speaker` without `&`, so fix those by hand.
- The port's CMake patches `components/esp_wifi/lib/esp32s3/libnet80211.a` inside
  the ESP-IDF tree (WIFITE), so IDF reports `v5.4.1-dirty`. That's expected.

## Not ported, and why

Ratings: **[easy port]** **[needs HAL work]** **[blocked]** **[illegal-skip]**

### Attack tools, skipped on purpose

| Unleashed app | Why it's skipped |
|---|---|
| `system/seed_capturer` | Collects Fix+Hop pairs from FAAC SLH / Genius / Erreka / BFT remotes for offline seed recovery: a rolling-code cloning pipeline. **[illegal-skip]** |
| `system/nice_o_code` | Recovers a Nice O-Code remote's installer code and writes a transmittable `.sub`: clones a rolling-code remote. **[illegal-skip]** |
| `system/secplus_pin` | Recovers the keypad PIN from a captured Security+ 2.0 signal: someone else's garage PIN. **[illegal-skip]** |
| `system/mfkey` | Recovers MIFARE Classic keys from nonces sniffed off a reader: the standard way to clone access badges you don't own. **[illegal-skip]** |
| `extra_resources/ibtnfuzzer`, `rfidfuzzer` UID lists | Credential fuzzing input; the T-Embed also has no iButton or 125 kHz hardware. **[illegal-skip]** |

### Blocked by hardware or the port's limits

| Item | Reason |
|---|---|
| `subghz/assets/keeloq_mfcodes`, `nice_flor_s`, `alutech_at_4n` | Encrypted with the Flipper secure-enclave key. Crypto is stubbed on this port, so they can't be decrypted. Only the plain-text `keeloq_mfcodes_user` list works. Not bypassed, by design. **[blocked]** |
| `system/t5577`, `lfrfid/assets/t5577_dict.lfrfid` | The T-Embed CC1101 has no 125 kHz LF front end. **[blocked]** |
| `extra_resources/swd_scripts` | No SWD probe app on this port. **[blocked]** |
| JS examples `bad_uart`, `gpio`, `i2c`, `spi`, `uart_echo*`, `usbdisk` | Need `js_serial/gpio/i2c/spi/usbdisk`, which are excluded from this port's static JS module set pending HAL work. **[needs HAL work]**, only on request. |

### Possible later ports

| Item | Rating | Notes |
|---|---|---|
| `nfc/assets/mf_plus_dict.nfc`, `mf_ultralight_aes_dict.nfc` | [needs HAL work] | The port's NFC app doesn't read these yet. Bring over the Unleashed NFC scenes that use them first. |
| `system/menu_styles` (PS4, Wii, DSi, Coverflow, ...) | [needs HAL work] | Unleashed loads menu styles as plugins from the loader (`loader_menu_style_load`); this port's loader has a fixed `MenuStyle` enum. Needs the loader plugin hook ported. |
| `system/sim800` | [needs HAL work] | `furi_hal_serial` on an external UART; a GSM module on the T-Embed's Grove port. |
| `services/gps`, `services/network`, `example_gps`, `example_network` | [needs HAL work] | New Unleashed services; `network` would map naturally onto ESP32 WiFi. |
| `example_canvas_buffer` | [easy port] | Example only. |
| Core apps (NFC, Sub-GHz, GUI, Archive, Bad USB) | [needs HAL work] | Both trees have diverged (100+ differing files in NFC and Sub-GHz). Cherry-pick individual features, don't sync wholesale. |

## Porting more later

1. **Sub-GHz protocol** (`lib/subghz/protocols`): copy `x.c/x.h` (and
   `common.c/h` if missing), add to `protocol_items.c/h`, rebuild firmware.
   Check `grep -o 'furi_hal_[a-z_]*'` against `components/furi_hal`. Rolling-code
   protocols: run `tools/unleashed_port/strip_encoder.py`.
2. **App as FAP**: put it under `applications_user/<app>`, simplify
   `application.fam` (no `targets=["f7"]`, no `fal_embedded`), run
   `./buildFap.sh applications_user/<app>` after a firmware build. If the FAP
   loader reports unresolved symbols, list them with
   `xtensa-esp32s3-elf-nm -u build_t_embed/fap/<app>.fap`, regenerate the table with
   `tools/gen_api_table.py` (see the header of
   `components/flipper_application/flipper_application/firmware_api.c`) and
   rebuild the firmware. Copy the `.fap` to `sdcard/apps/<Category>/`.
3. **NFC parser plugin**: add an `App()` to `applications/main/nfc/application.fam`, then `FAP_SOURCES=<abs path to file.c> FAP_ENTRY_OVERRIDE=<x>_plugin_ep
   FAP_STACK_OVERRIDE=0 FAP_OUTPUT_NAME=<x>_parser.fal FAP_EXTRA_INCLUDES="components/flipper_application/flipper_application components/datetime applications/main" ./buildFap.sh applications/main/nfc` (or `tools/build_nfc_parsers.sh` for all),
   then copy to `sdcard/apps_data/nfc/plugins/`.
4. **SD data**: keep the port's file and append, so existing order (which the
   universal remote depends on) never changes. Keep LF line endings: on Windows,
   set `git config core.autocrlf false` in this repo **and in ESP-IDF**, or the
   WIFITE `esp_wps.c` check and the `.sh` scripts break.
