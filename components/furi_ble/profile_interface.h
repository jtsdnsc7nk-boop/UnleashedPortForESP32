#pragma once

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef FURI_HAL_BT_ADV_NAME_LENGTH
#define FURI_HAL_BT_ADV_NAME_LENGTH 32
#endif

#ifndef GAP_MAC_ADDR_SIZE
#define GAP_MAC_ADDR_SIZE 6
#endif

typedef enum {
    GapPairingPinCodeVerifyYesNo = 0,
    GapPairingPinCodeDisplayOnly,
    GapPairingPinCodeInputOnly,
    GapPairingCount,
} GapPairing;

typedef struct {
    uint8_t mac_address[GAP_MAC_ADDR_SIZE];
    char adv_name[FURI_HAL_BT_ADV_NAME_LENGTH + 1];
    bool bonding_mode;
    GapPairing pairing_method;
    /* Fields below mirror Flipper's GapConfig so FAP profiles compile. The ESP32
     * stack advertises the serial/HID services itself and does not use them. */
    struct {
        uint8_t UUID_Type;
        uint16_t Service_UUID_16;
        uint8_t Service_UUID_128[16];
    } adv_service;
    uint16_t appearance_char;
    struct {
        uint16_t conn_int_min;
        uint16_t conn_int_max;
        uint16_t slave_latency;
        uint16_t supervisor_timeout;
    } conn_param;
} GapConfig;

/* Flipper names for pairing modes used by FAP profiles. */
#define GapPairingNone        GapPairingPinCodeVerifyYesNo
#define GapPairingPinCodeShow GapPairingPinCodeDisplayOnly

typedef void* FuriHalBleProfileParams;

struct FuriHalBleProfileTemplate;

typedef struct FuriHalBleProfileBase {
    const struct FuriHalBleProfileTemplate* config;
} FuriHalBleProfileBase;

typedef struct FuriHalBleProfileTemplate {
    FuriHalBleProfileBase* (*start)(FuriHalBleProfileParams profile_params);
    void (*stop)(FuriHalBleProfileBase* profile);
    void (*get_gap_config)(GapConfig* config, FuriHalBleProfileParams profile_params);
} FuriHalBleProfileTemplate;

#ifdef __cplusplus
}
#endif
