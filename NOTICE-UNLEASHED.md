# Third-party notice: Unleashed firmware

Parts of this branch come from the **Unleashed Flipper Zero firmware**:
<https://github.com/DarkFlippers/unleashed-firmware>, snapshot `4c55ea7`
(2026-11-28), licensed under the **GNU General Public License v3.0**.
Copyright remains with the Unleashed contributors and the Flipper Devices
authors whose work it builds on.

Material taken from it (see PORTING.md for how each item was adapted):

- `lib/subghz/protocols/`: `common.c/h`, `allstar_firefly`, `belkorn`
  (decode-only), `doorbell32`, `faac_tm`, `freezer`, `keyfinder2`, `nord_ice`,
  `prastel` (decode-only), `proteco`, `telcoma_edge`
- `applications_user/remote_analyzer/`: Remote Analyzer by @xMasterX
- `applications/main/nfc/plugins/supported_cards/`: `sevppk_tk.c`, `sk_tk.c`,
  `szppk_so.c`, `mf_classic_parser_util.h`
- `sdcard/infrared/assets/*.ir`: signals appended after the
  "Added from Unleashed firmware" marker
- `sdcard/nfc/assets/`: keys appended to `mf_classic_dict.nfc` and
  `mf_ultralight_c_dict.nfc`; `sev_id.nfc`, `sk_id.nfc`, `sz_id.nfc`
- `components/gui/modules/menu_style_ul_{grid,macintosh,3d}.c`: menu styles by
  @apfxtech. Macintosh is based on Ardutosh by @jhhoward (MIT) and 3D on
  arduino_3d_menu_oled by @upiir (MIT), as credited in each file.
- `applications/main/infrared/scenes/infrared_scene_universal_save*.c` and the
  related changes in the Infrared app and `lib/infrared/signal/infrared_brute_force.*`
- `applications/main/nfc/plugins/supported_cards/bambu*`: Bambu Lab spool
  parser by U-Zyn Chua (GPLv3)
- `sdcard/dolphin/`: `L2_FlipperCity`, `L3_Fireplace`, `L3_FlipperMustache`
  animations and `manifest.txt`
- `components/nfc/` and `applications/main/nfc/`: three-way merged with Unleashed
  (MIFARE Plus SL3, Ultralight AES, Texkom, key-dictionary manager and many fixes);
  `components/nfc/helpers/one_wire/maxim_crc.*` from Unleashed `lib/one_wire`
- `lib/subghz/protocols/`: 34 static protocols updated to Unleashed; Sub-GHz app fixes
- `applications_user/subghz_raw_edit/`: Sub-GHz RAW Edit v2.0 by Lechnio (GPLv3)
- `components/archive/`, `applications/system/js_app/`, `applications/main/bad_usb/`,
  `applications/services/storage/`, `components/gui/modules/{loading,text_input}.c`:
  merged with or patched from Unleashed
- `applications_user/example_canvas_buffer/`: 3D cube example by @apfxtech
- `sdcard/nfc/assets/mf_plus_dict.nfc`, `mf_ultralight_aes_dict.nfc`,
  `sdcard/badusb/assets/layouts/ja-JP.kl`, `sdcard/subghz/assets/keeloq_mfcodes_user.example`
- `sdcard/apps/Scripts/js_examples/`, `sdcard/subplaylist/example_playlist.txt`,
  `applications/system/js_app/examples/.../gui.js`

The full GPLv3 text, copied from the Unleashed repository, is in `LICENSE-GPL-3.0-Unleashed.txt` (also at
<https://www.gnu.org/licenses/gpl-3.0.txt>). Modified files carry a note
describing the ESP32 change. Original headers and author fields are kept.
