/**
 * @file serial_service.h
 * Flipper's BLE serial service API (targets/f7/ble_glue/services/serial_service.h)
 * on top of the ESP32 BleSerial GATT service.
 *
 * FAPs that define their own serial profile (pc_monitor, flight_monitor, ...)
 * call ble_svc_serial_start() from their profile's start callback. The service
 * advertises with the name from the profile's get_gap_config().
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>
#include <ble_serial.h>
#include <furi_hal_version.h>

/* Flipper defines this in the serial profile header, which FAPs carry their own
 * copy of (with a different value). Leave it to them. */
#undef BLE_PROFILE_SERIAL_PACKET_SIZE_MAX

#ifdef __cplusplus
extern "C" {
#endif

typedef struct BleServiceSerial BleServiceSerial;

BleServiceSerial* ble_svc_serial_start(void);

void ble_svc_serial_stop(BleServiceSerial* service);

void ble_svc_serial_set_callbacks(
    BleServiceSerial* service,
    uint16_t buff_size,
    SerialServiceEventCallback callback,
    void* context);

void ble_svc_serial_set_rpc_active(BleServiceSerial* service, FuriHalBtSerialRpcStatus status);

void ble_svc_serial_notify_buffer_is_empty(BleServiceSerial* service);

bool ble_svc_serial_update_tx(BleServiceSerial* service, uint8_t* data, uint16_t data_len);

#ifdef __cplusplus
}
#endif
