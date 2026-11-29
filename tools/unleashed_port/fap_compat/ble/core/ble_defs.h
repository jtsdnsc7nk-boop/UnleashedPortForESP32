/* FAP compat: the UUID type values from STM32 WPAN's ble_defs.h that FAP BLE
 * profiles use in GapConfig.adv_service. The ESP32 stack ignores them. */
#pragma once
#ifndef UUID_TYPE_16
#define UUID_TYPE_16  0x01U
#endif
#ifndef UUID_TYPE_128
#define UUID_TYPE_128 0x02U
#endif
