/**
 * @file serial_service.c
 * Flipper's ble_svc_serial_* API for FAP-defined serial profiles, backed by
 * the ESP32 BleSerial service (same GATT UUIDs as the STM32 serial service).
 */

#include <services/serial_service.h>
#include <furi_ble/profile_interface.h>

#include <furi.h>
#include <furi_hal_version.h>

#include <stdio.h>
#include <string.h>

struct BleServiceSerial {
    BleSerial* serial;
};

/* Profile being started, set by furi_hal_bt_change_app() around the
 * profile's start callback; its get_gap_config() supplies the name. */
static const FuriHalBleProfileTemplate* s_pending_template = NULL;
static FuriHalBleProfileParams s_pending_params = NULL;
/* Service created during the current profile start, picked up afterwards so
 * the HAL can wire connection events to the Bt service. */
static BleServiceSerial* s_started = NULL;

void ble_svc_serial_set_pending_profile(
    const FuriHalBleProfileTemplate* profile_template,
    FuriHalBleProfileParams params) {
    s_pending_template = profile_template;
    s_pending_params = params;
    if(profile_template) s_started = NULL;
}

BleSerial* ble_svc_serial_take_started(void) {
    BleServiceSerial* svc = s_started;
    s_started = NULL;
    return svc ? svc->serial : NULL;
}

BleServiceSerial* ble_svc_serial_start(void) {
    BleSerialConfig config = {0};
    GapConfig gap_config;
    memset(&gap_config, 0, sizeof(gap_config));
    if(s_pending_template && s_pending_template->get_gap_config) {
        s_pending_template->get_gap_config(&gap_config, s_pending_params);
    }
    if(gap_config.adv_name[0]) {
        /* On STM32 the name starts with the AD type byte (0x09); skip it. */
        const char* name = gap_config.adv_name;
        if((unsigned char)name[0] < 0x20 && name[1]) name++;
        strlcpy(config.device_name, name, sizeof(config.device_name));
        config.bonding = gap_config.bonding_mode;
        config.pairing = (BleSerialPairingMode)gap_config.pairing_method;
    } else {
        snprintf(
            config.device_name,
            sizeof(config.device_name),
            "Flipper %s",
            furi_hal_version_get_name_ptr());
        config.bonding = true;
        config.pairing = BleSerialPairingPinCodeVerifyYesNo;
    }
    /* MAC left zero: the ESP32 keeps its public address, so bonds made by the
     * phone survive switching between the default and FAP serial profiles. */

    BleServiceSerial* svc = malloc(sizeof(BleServiceSerial));
    svc->serial = ble_serial_alloc(&config);
    if(!svc->serial) {
        free(svc);
        return NULL;
    }
    s_started = svc;
    return svc;
}

void ble_svc_serial_stop(BleServiceSerial* service) {
    if(!service) return;
    if(s_started == service) s_started = NULL;
    if(service->serial) ble_serial_free(service->serial);
    free(service);
}

void ble_svc_serial_set_callbacks(
    BleServiceSerial* service,
    uint16_t buff_size,
    SerialServiceEventCallback callback,
    void* context) {
    if(!service || !service->serial) return;
    ble_serial_set_event_callback(service->serial, buff_size, callback, context);
}

void ble_svc_serial_set_rpc_active(BleServiceSerial* service, FuriHalBtSerialRpcStatus status) {
    if(!service || !service->serial) return;
    ble_serial_set_rpc_active(service->serial, status);
}

void ble_svc_serial_notify_buffer_is_empty(BleServiceSerial* service) {
    if(!service || !service->serial) return;
    ble_serial_notify_buffer_is_empty(service->serial);
}

bool ble_svc_serial_update_tx(BleServiceSerial* service, uint8_t* data, uint16_t data_len) {
    if(!service || !service->serial) return false;
    return ble_serial_tx(service->serial, data, data_len);
}
