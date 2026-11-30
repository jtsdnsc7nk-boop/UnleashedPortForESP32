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
| Main-menu styles Grid, Macintosh, 3D (`@apfxtech`) | Firmware (`components/gui`) | The port already draws 9 menu styles inside `components/gui/modules/menu.c` (List, Wii, DSi, PS4, Vertical, C64, Compact, MNTM, CoverFlow), so Unleashed's plugin loader isn't needed. The 3 styles the port lacked are compiled in as `menu_style_ul_*.c` with the drawing code unchanged. `menu_style_unleashed.h` gives them Unleashed's `MenuModel`/`MenuStyle` shape, and `menu.c` hands them a view of its own model. Appended to the `MenuStyle` enum, so saved settings keep their meaning. They're selected in Settings → Interface → Menu style. All three use Left/Right input mode, so turning the wheel steps through items. | In firmware |
| Infrared: save a Universal Remote button | Firmware | Unleashed's `universal_save` / `_name` / `_done` scenes, plus `infrared_brute_force_load_signal()` / `_get_current_record_name()` in `lib/infrared`. While a universal remote is sending, pause it, pick the signal, then press **Down** (on the T-Embed: hold and turn the wheel) to save that signal to a new or existing remote. The port's ESP32 IR settings code is untouched. | In firmware |
| Dolphin animations `L2_FlipperCity`, `L3_Fireplace`, `L3_FlipperMustache` | SD data | Compiled from Unleashed's PNGs with Unleashed's `scripts/assets.py dolphin`; the output is byte-identical to the port's existing `.bm` files. `sdcard/dolphin/manifest.txt` is now Unleashed's. | Done |
| Bambu Lab filament tag parser (U-Zyn Chua) | `.fal` plugin | Reads the filament type, colour and weight from your own spool tags. The port already shipped a prebuilt `bambu_parser.fal` with no source; it is now built from Unleashed's source in this tree. | `.fal` builds, 0 unresolved symbols |
| Remote Analyzer (`@xMasterX`) | FAP | Upstream ships 3 `fal_embedded` plugins loaded via PluginManager; `buildFap.sh` has no `fal_embedded`, so all sources are linked into one `.fap` and `helpers/ra_plugin_loader.c` resolves the plugins from a static table. Scene code unchanged. CC1101 access (`cc1101_*` on `furi_hal_spi_bus_handle_subghz`) maps 1:1 to the port's driver. Local `subghz_protocol_decoder_base_get_type()` fallback (this port lacks Unleashed's `get_type` slot). 46 firmware symbols exported in `firmware_api.c`. | `remote_analyzer.fap` builds, 0 unresolved symbols |
| Music Player | Firmware (`applications/main/music_player`) | Wasn't ported from Unleashed; the gap was that the original Flipper/Unleashed "Music Player" app had never been built in, even though the HAL it needs already was: `lib/music_worker` (the `.fmf`-ringtone-to-speaker library) and the T-Embed's I2S speaker (`BOARD_HAS_SPEAKER`) were both already present and used elsewhere (`speaker_debug`), just with no front-end app. Built the UI from the `music_player` FAP in xMasterX's [all-the-plugins](https://github.com/xMasterX/all-the-plugins) (`base_pack/music_player`, GPL-3.0) instead of carrying its own bundled copy of the worker: it now calls this port's `lib/music_worker` directly, which gained `music_worker_pause()`/`_resume()` (a `paused` flag the playback thread checks, added to `lib/music_worker/music_worker.c`) so play/pause keeps its position. Registered as a built-in `MENUEXTERNAL` app (`fam_config.py`, icon `I_music_10px`, already in `assets_icons.h`) rather than a FAP, so the bundled demo tune (`Marble_Machine.fmf`, the same file every Flipper/Unleashed firmware ships, taken here from `applications/main/clock_app/resources/music_player/`) lives directly at `sdcard/apps_data/music_player/` instead of being copied from FAP assets at first run. | In firmware |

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
  hash-verified), then smoke-tested on the device screen; see
  [Device test results](#device-test-results).
- Windows build notes: ESP-IDF's `export.sh` refuses MSYS/Git Bash, so for
  `buildFap.sh` set `IDF_PATH` and put the xtensa toolchain `bin` on `PATH` by hand;
  `tools/fam/compile_icons.py` needs Pillow; `tools/add_symbol.py` needs
  `PYTHONUTF8=1` and writes CRLF on Windows (convert back to LF); it also emits
  data objects such as `gpio_speaker` without `&`, so fix those by hand.
- The port's CMake patches `components/esp_wifi/lib/esp32s3/libnet80211.a` inside
  the ESP-IDF tree (WIFITE), so IDF reports `v5.4.1-dirty`. That's expected.

## Device test results

Smoke test on 2026-11-28: LilyGo T-Embed CC1101 running this branch's firmware
(qFlipper shows firmware 1.4.3, hardware `1F32B0C0`). The device was driven
through qFlipper 1.3.3's screen stream in qFlipper mode (USB `0483:5740`, COM6).
Only the tester's own remote was used, and nothing was transmitted. Screenshots
are in `C:\fz\out\device_test_2026-11-28\` (outside the repo), numbered as below.

| Check | Result | Notes |
|---|---|---|
| Boot to desktop | **Pass** | Desktop and idle animation, no crash. The device stayed up for the whole session, apart from the two RPC hangs below that needed a manual restart. (01, 18) |
| Sub-GHz → Read | **Pass** | Opens and listens (433.07 MHz, AM650, external CC1101). Nothing decoded on the fixed frequency. With hopping on, the tester's remote decoded as **Somfy Keytis** at 433.92 MHz AM (1/55). Somfy Keytis was already in the port. None of the 10 new decoders could be tried on air (no matching remote), so they are **untested** on the device. (02, 03) |
| Apps → Sub-GHz → Remote Analyzer | **Pass** (after re-upload) | First try: hourglass, then straight back to the file list with no error message. The `.fap` read back from the SD card had the right size but 29 corrupted bytes at offset `0x17018`, although qFlipper had reported the upload as successful (see the upload bugs below). After a re-upload that read back byte-identical, it launched: the menu (Read / Decode RAW File / Frequency Analyzer / How to use) works, the Frequency Analyzer reacted to the remote at 433.44–433.46 MHz with strong RSSI (Somfy transmits at 433.42 MHz), the About screen ("How to use") opens, and Back exits cleanly to the file list. Minor: the About text says "internal radio"; on the T-Embed the CC1101 is the external module. (04–08) |
| Apps → Scripts → js_examples | **Pass** | `gui.js`: the demo menu opens, views switch ("Empty screen" and back), and it exits with `--- DONE ---`. `math.js`: all visible results correct (min 3, pow 8, sign −1, sin(π/2) 1, sqrt 5, trunc 5). (09–11) |
| Infrared → Universal Remotes → TV, Audio | **Pass** (UI only) | Both remotes open with their button layouts (TV: Power/Mute/Channel/Volume; Audio: Power/Mute/Play/Pause/Prev/Next/Volume). Nothing was transmitted. The universal remote only parses the `.ir` database when a button is pressed, so the merged DB entries were not exercised. (12, 13) |
| NFC app | **Pass** (app opens) | Read / Clone / Extract MFC Keys / Saved menu. (14) |
| NFC parsers SZPPK, SK, SEVPPK | **Untested** | They need the matching Russian regional transit cards. None was available. The `.fal` files are on the SD card. |

### Second round (commit `eaef422`), tested 2026-11-28

Flashed over USB with all hashes verified. The SD files were copied with a card
reader and every branch-touched SD file was compared byte for byte (67 files: 38
copied, 29 already correct). `infrared/assets/tv.ir` on the card did not match
and was replaced, most likely damage from the earlier qFlipper upload. The
screen was checked through qFlipper's stream.

| Check | Result | Notes |
|---|---|---|
| Boot on new firmware | **Pass** | qFlipper connects and reports firmware 1.4.3. |
| Menu style Grid | **Pass** | 5×3 icon grid with name and `n/12` counter. Right steps one item (1→2), Down moves one row (2→7), Down again goes to the last row (Settings 12/12). OK opens the item. |
| Menu style Macintosh | **Pass** | Mac OS window titled with the device name, with labelled icons and a scrollbar. Right, Down, Left wrap-around to Settings, and scrolling all work. The settings label "Macintosh" was cut off ("<intosh"), so it's now "Mac" (built, not yet flashed). |
| Menu style 3D | **Pass** | Rotating carousel that animates between items, with the label under the selected icon. Left wraps to Settings. The tester's menu style was set back to List afterwards. |
| New dolphin animations | **On card, not observed** | Files verified on the card. The desktop picks animations at random by level, so they weren't forced on screen. |
| IR universal save | **Untested on device** | Needs a universal remote to start transmitting before it can be paused, and nothing was transmitted in this test. |
| Bambu parser | **Untested** | Needs a Bambu Lab spool tag. |

After the card swap, qFlipper's device page shows "Databases: missing" where it
showed "installed" before. The card's `Manifest` file wasn't touched, so this is
noted here but not yet explained.

### Third round: full NFC sync and the rest (commits `7003cf8`..`e5f6c9c`)

Method: `tools/unleashed_port/nfc_sync.py` and the include-agnostic
`tools/unleashed_port/unleashed_sync.py` find the Unleashed commit each port directory is closest
to, then three-way merge per file: Unleashed's version where the port never changed the file, the
port's where Unleashed never did, `git merge-file --diff3` where both did, conflicts resolved by
hand. Port-specific code (PN532, Chameleon, encoder navigation, static linking) is kept.

| Area | Base | What came over |
|---|---|---|
| `components/nfc` (lib) | `b1796cc28d` (168/222 identical) | MIFARE Plus SL3 read, dictionary attack and emulation (AES-128 via mbedtls), Ultralight AES, Texkom protocol, MIFARE Plus 2K SL1 detection, FeliCa/EMV/Classic/Ultralight/DESFire/SLIX/Type 4 fixes. 2 conflicts resolved: MFC detection keeps the port's SAK-only path (PN532 can't send raw AUTH) plus Unleashed's Plus 2K check. |
| NFC app | `4cc5b089ff` (254/296) | Generic key-dictionary manager for Classic, Plus, UL-C and UL-AES (replaces the 12 per-protocol key scenes), MIFARE Plus info/version/keys/update-from-card scenes, UL-AES dictionary attack, per-protocol "extra scenes" (added to the port's statically linked protocol support), progress bar in the loading view. All 45 parser plugins rebuilt. |
| Texkom on PN532 | | `FuriHalNfcTechTexkom` added; the PN532 HAL refuses it and the scanner skips it. |
| Sub-GHz | per file | 34 static protocols the port carried unmodified updated to Unleashed HEAD (Feron checksum, Nero Radio detection...). Rolling-code protocol files untouched. Commits applied: long-name rename, 317.0/336.1 MHz, IgnoreFilter, RAW More -> Edit, Ansonic/CAME Twee false positives, unknown-preset exit + Security+ 2.0 leak, CLI on the internal radio. New optional decoder `get_type` slot (no firmware caller yet, so older FAP-defined protocols are unaffected). |
| Sub-GHz RAW Edit | | v1.7 -> v2.0 (SD-backed, copy/paste, undo, decode, locate), button picker disabled. |
| Archive | `ee59533631` (17/23) | Safer selection in partly loaded folders, text-only Show, Phone/T5577 types. |
| JS app, Infrared, Bad USB, Storage | 63/67, 42/48, 19/30, 17/21 | `usbdisk.createImage`, event loop and subghz module fixes; Bad USB `DUCKY_LANG`; storage external API rework and SD icon repaint; TextInput overflow fix in the GUI. |
| SD | | `mf_plus_dict.nfc`, `mf_ultralight_aes_dict.nfc`, `ja-JP.kl`, `keeloq_mfcodes_user.example`. |
| Examples | | `example_canvas_buffer` ("[GUI] 3D cube") as a FAP in `apps/Examples`. |
| About | | Shows "Unleashed Firmware port / by k0zer0" (`components/toolbox/fw_version.h`). |

Build: firmware and all FAPs/`.fal` build with 0 unresolved symbols. On-device check of this round:
see below.

### qUnleashed and the ESP32 app pack (commits `601cb4b`..`2563341`)

**qUnleashed** (DarkFlippers' companion app) connects to this port over Bluetooth on iOS with no
changes: the port already implements Flipper's BLE serial service (data, flow-control and
RPC-status characteristics), advertises "Flipper <name>", and speaks every protobuf message the app
uses except Unleashed's GPS/network-sharing extension. Its firmware updater can't brick the device:
the port only accepts ESP32 images and answers Flipper `.fuf` packages with "manifest invalid".

**App installs.** qUnleashed's catalog delivers Flipper Zero (ARM Cortex-M) `.fap` files, which the
ESP32 can't execute, and its source builds run on DarkFlippers' server, which also produces ARM. So:

- `tools/unleashed_port/atp_autoport.py` builds xMasterX/all-the-plugins (the pack qUnleashed's
  Unleashed catalog serves) for this port, 12 apps in parallel, adds the port's infrared/subghz
  include paths and `fap_compat/` shims, and with `fix-symbols --apply` exports every symbol the apps
  miss that the firmware (or libc/libm) already defines. Four rounds took the pack from 38 to
  **191 apps** building with 0 unresolved symbols: 34 Infrared, 20 Sub-GHz, 13 NFC, 58 games,
  32 tools, 14 GPIO, 12 media, others.
- The loader (`components/loader/loader.c`) checks the ELF machine of a `.fap` before loading it.
  For an ARM file it runs `/ext/apps_esp32/<same file name>.fap` instead, and the ARM file stays where
  the installer put it, so qUnleashed still lists, updates and deletes the app normally. With no
  ESP32 build it shows "Flipper Zero (ARM) app. No ESP32 build" rather than a preload error.
- `applications/services/expansion_esp32`: a no-op "expansion" record so apps that pause the
  Flipper expansion port before using GPIO run (there is no such port here).
- ~450 firmware exports added for these apps. 125 kHz RFID exports were left out (no LF hardware).

Not built, on purpose: deauthers, Evil Portal, MouseJack and its sniffer, Mifare/UL-C fuzzers and key
crackers, BLE spam, Tesla charge-port opener, padlock combo cracker (`DENYLIST` in the script).
Not buildable without real porting (179): apps that program STM32 peripherals directly (`TIM2`,
`DWT`, `stm32wbxx_ll_*`), use the expansion UART (`furi_hal_serial_*`, not implemented here), PWM,
125 kHz RFID, C++ runtime or bundled crypto libraries. `report.md` in the pack output lists each app
with its reason.

The built pack is kept outside the repository (`C:\fz\out\atp_esp32\pack_final\apps_esp32`, 8.6 MB)
because the apps carry their own licenses; copy it to `/ext/apps_esp32/` on the SD card. Rebuild any
time with:

```
python tools/unleashed_port/atp_autoport.py build <all-the-plugins> <out> -j 12
python tools/unleashed_port/atp_autoport.py fix-symbols <out> --apply   # then rebuild firmware + rerun
```

**Installs from the catalog.** Two fixes in the RPC device info made installs work (they failed
in qUnleashed and on PC): the device now reports target f7 and Unleashed's API 88.27 to the catalog
(`components/furi_hal/furi_hal_info.c`; the FAP loader and About screen keep the real values), and
its keys use Flipper's layout (`firmware_api_major`, not `firmware_api.major`), which is where the
apps look for the API version. Tested end to end: Reversi downloaded from the catalog, uploaded over
RPC, MD5-verified, launched, and the ESP32 build ran. If the catalog moves to a new API major
(89.x), raise `FURI_HAL_INFO_CATALOG_API_MAJOR`.

**Bluetooth category.** Most of the catalog's Bluetooth apps aren't in all-the-plugins, so
`atp_autoport.py fetch-catalog Bluetooth <src root>` downloads the catalog's source bundles for a
category, skips `DENYLIST` apps, and leaves out apps whose bundle has no license file. 8 of the 9
licensed apps build and run: Bluetooth Remote (`hid_ble`), Anki Remote, Claude Remote, BLE Beacon,
PC Monitor, Flight Monitor, FlipTok Live, PC Health Remote. Each was launched on the device and seen
advertising from a PC scan (serial apps under their own names, HID apps as "Control <name>").
Firmware work this needed:

- `ble_svc_serial_*` (Flipper's serial service API, `components/furi_ble/services/serial_service.h`,
  implemented on the ESP32 BleSerial service) for apps that bring their own serial profile. The
  service takes its advertising name from the profile's `get_gap_config()`.
- The BT HAL tracks which service backs the current profile, so advertising starts for app-defined
  profiles too (it only knew the two built-in templates).
- **The BLE stack is restarted on every profile switch.** Bluedroid has one GATT-server callback and
  keeps registered GATT apps; after the first switch (to HID, or back to serial) the next service
  never got its registration event, so HID never advertised and the default serial profile didn't
  come back until a reboot. This affected the built-in Bluetooth Remote too. Bonds are stored in NVS
  and survive the restart (about 200 ms).
- `GapConfig` gained Flipper's `adv_service`/`appearance_char`/`conn_param` fields and pairing names;
  the BLE local name now starts with the 0x09 AD-type byte like STM32, which app profiles skip.
- `input.h` includes `furi.h` (Unleashed's does, through `storage.h`), and `fap_compat/` gained
  `ble/core/ble_defs.h` and `profiles/serial_profile.h`.
- The autoporter builds the app a folder is named after when its manifest defines several
  (`hid_ble` also defines `hid_usb`; `buildFap.sh` only reads the first).

Not done: **Kindle Click** registers its own GATT service through `furi_ble/event_dispatcher.h` and
`ble_gatt_*`, which the port doesn't have yet. **MagicBand+ Lights** is built on the BLE Spam engine
and makes everyone's MagicBands nearby react, so it's denylisted like BLE Spam. Eight apps ship no
license file in their bundle (BT Trigger, FindMy Flipper, BTHome, Claude Buddy, Android KB Bridge,
Now Playing, Kota, BLE Clipboard) and were not fetched.

### Bugs found: RPC storage writes (qFlipper upload)

The new SD files were uploaded through qFlipper's file manager. Two problems
showed up, both in this port's RPC/USB storage-write path rather than in the
ported content:

1. **Large writes hang the RPC session.** Uploading `ac.ir` (346 KB) together
   with `tv.ir` and `audio.ir` stopped at 49% with `Storage Write ... ERROR:
   Operation timeout`. After that every RPC call timed out (ScreenStream,
   Storage Info) while the device UI stayed responsive and USB stayed
   enumerated, and only a device restart recovered it. A second try with
   `ac.ir` alone succeeded. Uploading `files.txt` (446 KB) alone reproduced the
   hang at about 85%. (15–17)
2. **Silent data corruption.** The first `remote_analyzer.fap` upload (141 KB)
   was reported as successful but read back with 29 wrong bytes in one 62-byte
   window. A re-upload was byte-identical. The other uploads were not read back,
   so other files on the card may also be affected. The corrupted copy is kept
   as `remote_analyzer_corrupt_readback.fap` in the screenshot folder.

Until this is fixed, copy large or important SD files with a card reader, or
read them back to check them after a qFlipper upload. `files.txt` (an SD
manifest only) was not uploaded to the device for this reason.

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
| Unleashed rolling-code transmit additions: Add Manually for BelKorn, FAAC FIX, Nice O-Code, Hiland, Alutech "smart clone packs", KeeLoq counter modes | They create transmittable frames for rolling-code systems, i.e. clone a remote's next codes. Kept out, matching the decode-only choice for rolling codes. **[illegal-skip]** |
| Sub-GHz RAW Edit button picker | Re-encodes a captured rolling-code remote for a button it never sent. RAW Edit v2.0 is ported with only this picker disabled (`btn_probe`). **[illegal-skip]** |
| JS examples `bad_uart`, `gpio`, `i2c`, `spi`, `uart_echo*`, `usbdisk` | Need `js_serial/gpio/i2c/spi/usbdisk`, which are excluded from this port's static JS module set pending HAL work. **[needs HAL work]**, only on request. |

### Possible later ports

| Item | Rating | Notes |
|---|---|---|
| `system/sim800`, Archive `Phone` tab use, JS `serial` module, UART JS examples | [needs HAL work] | The port has no `furi_hal_serial` implementation. On the T-Embed CC1101 the only UART header (GPIO 43/44) doubles as the NRF24 CE/CSN lines and is only free in the external-UART build profile. |
| `services/gps`, `services/network`, `example_gps`, `example_network` | [needs HAL work] | New Unleashed services; GPS needs the same UART, `network` would map onto ESP32 WiFi. |
| Desktop, Loader, most of GUI | [needs HAL work] | Momentum-based in this port (27/80, 1/13 and 31/101 files match any Unleashed version). Merged wholesale they would wipe out the port's Momentum features; Unleashed APIs are brought over one at a time as merged code needs them (e.g. the `loading` view). |
| Sub-GHz receive-history locking (Unleashed #1240) | [needs HAL work] | Only 7 of 11 hunks apply to the port's receiver scene; a half-applied locking change could deadlock, so it was left out. |
| KeeLoq half-rate (`KL HR`) decoder changes | [blocked] | Rolling-code decoder that relies on the encrypted manufacturer keystore, which this port can't decrypt. |
| Texkom on the FatalCore (ST25R3916) board | [needs HAL work] | Its HAL tech table has no Texkom entry yet; the scanner skips Texkom, so it's never selected. The PN532 boards can't do Texkom at all. |

### Already present in the port in its own form

| Unleashed feature | Port equivalent |
|---|---|
| Desktop Quick Settings (brightness / volume / vibro from the lock menu) | Lock screen style "Momentum" (Control Center grid with sliders) |
| Sub-GHz radio and signal settings, Add Manually, frequency analyzer (moved to plugins in Unleashed) | Built-in scenes `radio_settings`, `signal_settings`, `set_type`, frequency analyzer |
| Bad USB keyboard layouts | `sdcard/badusb/assets/layouts` with the port's own loader (Unleashed only moved the code into `ducky_layout.c`) |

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

## Installing (T-Embed CC1101)

`python tools/unleashed_port/make_release.py` writes three files to `dist/` (then
`py -3.13 tools/installer/build_installer.py` adds the installer `.exe`):

- `unleashed-k0zer0-t_embed-<ver>-full.bin`: whole flash image for a first install. Flash it at
  offset `0x0` with esptool (`python -m esptool --chip esp32s3 write_flash 0x0 <file>`) or the
  ESP web flasher, with the T-Embed in normal USB mode.
- `unleashed-k0zer0-t_embed-<ver>-parts.zip`: bootloader, partition table, app and OTA data with
  `flash_args`, for `esptool write_flash @flash_args`.
- `unleashed-k0zer0-t_embed-<ver>-qflipper.tgz`: qFlipper "Install from file" package for a
  T-Embed already running this port. qFlipper uploads the folder inside it to `/ext/update/` and
  starts the update from `update.fuf`, which on this port is the ESP32 app image; the updater
  checks it is an ESP32-S3 `furi_esp32` image whose version carries `+lilygo_t_embed_cc1101`
  (images for other boards are refused) and flashes it into the inactive OTA slot.

**First-install app.** A new T-Embed has no qFlipper mode, so first installs use
`tools/installer/tembed_installer.py`, built into `unleashed-k0zer0-t_embed-<ver>-installer.exe`
by `py -3.13 tools/installer/build_installer.py` (PyInstaller, one file; the build venv lives in
`../out/installer_venv`). It bundles the release `*-parts.zip` and runs esptool in-process:
`flash-id` (checks for an ESP32-S3, fills chip/flash/MAC), then `write-flash` of all parts at
921600 baud (falls back to 115200), with `--erase-all` when *Clean install* is on, then a hard
reset. It refuses firmware whose version lacks `+lilygo_t_embed_cc1101`, finds the T-Embed by the
Espressif USB VID (0x303A), and recognises this port's qFlipper mode (VID 0x0483) and asks the user
to close qFlipper first. The UI follows qFlipper's layout in red with its own pixel font and
T-Embed drawing (no Flipper artwork). Tested on the device: two installs from the app, both
successful, the T-Embed booted the port afterwards.

**qFlipper install, how it works.** Writing the 3.7 MB upload to the SD card over RPC stalled (the
SD driver's PSRAM bounce path; an SD-only test writing from a PSRAM buffer froze the device). So the
RPC storage handler recognises `/ext/update/<dir>/update.fuf` when it starts with a valid T-Embed
image and streams it straight into the inactive OTA slot (`fw_ota_stream_*`); `system_update_request`
on that path then succeeds, and the UPDATE reboot just switches the boot slot. Flash writes run on a
dedicated task with an internal-RAM stack: Furi threads have PSRAM stacks, and `esp_ota_write` from
the RPC thread crashed the device. Other fixes on the way: console logs are held in RAM in qFlipper
mode (the ROM console blocked per character without a host) and printed when the PC next writes to
the debug port; RPC upload frames are copied to internal DMA RAM before SD writes. Tested: qFlipper
1.3.3 "Install from file" → Success, device reboots into the new image and reconnects.

Firmware identity: device info reports "0.2.0 by k0zer0" (short enough for qFlipper's field), build date as dd-mm-yyyy, branch `unleashed-k0zer0`,
origin `Unleashed`/`k0zer0`, and the git commit. The Wi-Fi firmware and SD updaters no longer pull
from the original port's server (that would replace this firmware); set `BOARD_FW_OTA_URL` /
`BOARD_SD_UPDATE_URL` to use your own release folder.
