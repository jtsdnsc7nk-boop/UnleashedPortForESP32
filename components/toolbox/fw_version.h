#pragma once

/* Project identity shown in About. The screen shows the project and its
 * author first, then the device this build runs on, then the version. */
#define FURI_ESP32_PROJECT_NAME   "Unleashed Firmware port"
#define FURI_ESP32_PROJECT_AUTHOR "by k0zer0"
/* Built on Sor3nt's Flipper-Zero-ESP32-Port and Unleashed firmware (see NOTICE-UNLEASHED.md) */

#define FURI_ESP32_VERSION      "0.2.1"
#define FURI_ESP32_VERSION_NAME "Unleashed port by k0zer0"
/* What apps (qUnleashed, Flipper app, qFlipper) show as the firmware version.
 * This is the release-build string: "<version> by k0zer0". */
#define FURI_ESP32_FW_VERSION   FURI_ESP32_VERSION " by k0zer0"
#define FURI_ESP32_GIT_BRANCH   "unleashed-k0zer0"
#define FURI_ESP32_GIT_ORIGIN   "k0zer0"
#define FURI_ESP32_VERSION_FULL FURI_ESP32_VERSION " - " FURI_ESP32_VERSION_NAME

/* Set to 1 between releases, while testing a work-in-progress build: the
 * "firmware_version" shown in qUnleashed / qFlipper / the About screen then
 * reads "Dev <short git hash> by k0zer0" instead of the release string above
 * (version.c builds that from FW_GIT_HASH, computed at compile time) - the same
 * "Dev <hash>" convention official Flipper firmware uses for its own dev/
 * nightly channel builds. PROJECT_VER (the embedded app image version used for
 * release file names and the board lock) still comes from FURI_ESP32_VERSION
 * above either way, so this toggle only changes what's displayed, not which
 * files a dev build is compatible with. Set back to 0 to cut a numbered
 * release. */
#define FURI_ESP32_DEV_BUILD 1
