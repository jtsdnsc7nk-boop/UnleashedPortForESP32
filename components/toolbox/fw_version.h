#pragma once

/* Project identity shown in About. The screen shows the project and its
 * author first, then the device this build runs on, then the version. */
#define FURI_ESP32_PROJECT_NAME   "Unleashed Firmware port"
#define FURI_ESP32_PROJECT_AUTHOR "by k0zer0"
/* Built on Sor3nt's Flipper-Zero-ESP32-Port and Unleashed firmware (see NOTICE-UNLEASHED.md) */

#define FURI_ESP32_VERSION      "2.0.0"
#define FURI_ESP32_VERSION_NAME "Unleashed port by k0zer0"
/* What apps (qUnleashed, Flipper app, qFlipper) show as the firmware version */
#define FURI_ESP32_FW_VERSION   FURI_ESP32_VERSION " Unleashed by k0zer0"
#define FURI_ESP32_GIT_BRANCH   "unleashed-k0zer0"
#define FURI_ESP32_GIT_ORIGIN   "k0zer0"
#define FURI_ESP32_VERSION_FULL FURI_ESP32_VERSION " - " FURI_ESP32_VERSION_NAME
