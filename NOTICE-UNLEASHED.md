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
- `sdcard/apps/Scripts/js_examples/`, `sdcard/subplaylist/example_playlist.txt`,
  `applications/system/js_app/examples/.../gui.js`

The full GPLv3 text, copied from the Unleashed repository, is in `LICENSE-GPL-3.0-Unleashed.txt` (also at
<https://www.gnu.org/licenses/gpl-3.0.txt>). Modified files carry a note
describing the ESP32 change. Original headers and author fields are kept.
